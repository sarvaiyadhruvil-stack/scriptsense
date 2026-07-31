from typing import Dict, Any, List
from bson import ObjectId
from datetime import datetime, timedelta

async def get_teacher_dashboard_stats(db) -> Dict[str, Any]:
    """
    Computes dashboard analytics for teachers.
    Returns: total submissions count, average AI score, and high-risk count.
    """
    # 1. Total submissions
    total_submissions = await db.submissions.count_documents({})
    
    # 2. Average AI score and High Risk Count (ai_probability >= 70)
    avg_ai_prob = 0.0
    high_risk_count = 0
    
    if total_submissions > 0:
        # Aggregation for average
        pipeline = [
            {"$group": {
                "_id": None,
                "avg_score": {"$avg": "$ai_probability"}
            }}
        ]
        cursor = db.submissions.aggregate(pipeline)
        result = await cursor.to_list(length=1)
        if result:
            avg_ai_prob = round(result[0]["avg_score"], 1)
            
        # Count high-risk
        high_risk_count = await db.submissions.count_documents({"ai_probability": {"$gte": 70.0}})
        
    # 3. Smart Teacher Insights (Part 17)
    insights = []
    
    # - Students with 3+ submissions all above 70% AI probability
    if total_submissions > 0:
        pipeline_high_risk = [
            {"$match": {"ai_probability": {"$gte": 70.0}}},
            {"$group": {"_id": "$user_id", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gte": 3}}}
        ]
        high_risk_cursor = db.submissions.aggregate(pipeline_high_risk)
        high_risk_users = await high_risk_cursor.to_list(length=100)
        for user in high_risk_users:
            insights.append({"type": "high_risk_student", "user_id": str(user["_id"]), "message": f"Student has {user['count']} submissions with >70% AI probability."})
            
        # - Submissions with prompt leakage flags
        pipeline_leakage = [
            {"$match": {"prompt_leakage_flags": {"$exists": True, "$not": {"$size": 0}}}},
            {"$limit": 5}
        ]
        leakage_cursor = db.submissions.aggregate(pipeline_leakage)
        leakage_subs = await leakage_cursor.to_list(length=5)
        for sub in leakage_subs:
            insights.append({"type": "prompt_leakage", "submission_id": str(sub["_id"]), "message": f"Prompt leakage detected in submission '{sub.get('file_name')}."})
            
    return {
        "total_submissions": total_submissions,
        "average_ai_probability": avg_ai_prob,
        "high_risk_submissions_count": high_risk_count,
        "insights": insights
    }

async def get_student_submission_summary(db) -> List[Dict[str, Any]]:
    """
    Returns all submissions with student names.
    """
    pipeline = [
        {
            "$lookup": {
                "from": "users",
                "let": {"student_id_str": "$user_id"},
                "pipeline": [
                    {"$addFields": {"user_id_obj": {"$toObjectId": "$_id"}}},
                    # Or check matching strings if user_id was stored as string
                    {"$match": {
                        "$expr": {
                            "$or": [
                                {"$eq": [{"$toString": "$_id"}, "$$student_id_str"]},
                                {"$eq": ["$email", "$$student_id_str"]} # fallback if email is used
                            ]
                        }
                    }}
                ],
                "as": "student"
            }
        },
        {"$unwind": {"path": "$student", "preserveNullAndEmptyArrays": True}},
        {"$sort": {"created_at": -1}}
    ]
    
    cursor = db.submissions.aggregate(pipeline)
    results = await cursor.to_list(length=100)
    
    summaries = []
    for doc in results:
        student_info = doc.get("student") or {}
        summaries.append({
            "id": str(doc["_id"]),
            "student_name": student_info.get("name", "Unknown Student"),
            "student_email": student_info.get("email", "N/A"),
            "file_name": doc.get("file_name", doc.get("filename", "N/A")),
            "ai_probability": doc.get("ai_probability", 0.0),
            "confidence_level": doc.get("confidence_level", "Medium"),
            "created_at": doc.get("created_at")
        })
    return summaries

async def get_student_details(student_id: str, db) -> Dict[str, Any]:
    """
    Retrieves full metrics for a single student including submission trends and style profile.
    """
    # 1. Fetch student info
    student = None
    try:
        if ObjectId.is_valid(student_id):
            student = await db.users.find_one({"_id": ObjectId(student_id)})
    except Exception:
        pass
        
    if not student:
        student = await db.users.find_one({"_id": student_id})
    if not student:
        student = await db.users.find_one({"email": student_id})
        
    if not student:
        return {}
        
    # Get actual user string ID
    actual_student_id = str(student["_id"])
        
    # 2. Submissions list
    cursor = db.submissions.find({"user_id": actual_student_id}).sort("created_at", -1)
    submissions = await cursor.to_list(length=100)
    
    # If no submissions found by ID, try searching by email string (just in case)
    if not submissions:
        cursor = db.submissions.find({"user_id": student.get("email")}).sort("created_at", -1)
        submissions = await cursor.to_list(length=100)
    
    total_subs = len(submissions)
    avg_ai = 0.0
    if total_subs > 0:
        avg_ai = sum(s.get("ai_probability", 0.0) for s in submissions) / total_subs
        
    # 3. Writing Profile info
    profile = await db.writing_profiles.find_one({"user_id": actual_student_id})
    if not profile:
        profile = await db.writing_profiles.find_one({"user_id": student.get("email")})
    
    # Serialize submissions
    serialized_subs = []
    for sub in submissions:
        serialized_subs.append({
            "id": str(sub["_id"]),
            "file_name": sub.get("file_name", sub.get("filename", "Unknown")),
            "ai_probability": sub.get("ai_probability", 0.0),
            "human_probability": sub.get("human_probability", 100.0),
            "confidence_level": sub.get("confidence_level", "Medium"),
            "created_at": sub.get("created_at")
        })
        
    serialized_profile = None
    if profile:
        serialized_profile = {
            "id": str(profile["_id"]),
            "user_id": str(profile["user_id"]),
            "sample_count": len(profile.get("samples", [])),
            "avg_sentence_length": profile.get("avg_sentence_length", 0.0),
            "vocabulary_richness": profile.get("vocabulary_richness", 0.0),
            "style_metrics": profile.get("style_metrics", {}),
            "updated_at": profile.get("updated_at")
        }
        
    return {
        "id": str(student["_id"]),
        "name": student.get("name", "Unknown"),
        "email": student.get("email", ""),
        "total_submissions": total_subs,
        "average_ai_probability": round(avg_ai, 1),
        "submissions": serialized_subs,
        "writing_profile": serialized_profile
    }

async def get_admin_dashboard_stats(db) -> Dict[str, Any]:
    """
    Computes platform-wide metrics for admins.
    """
    total_users = await db.users.count_documents({})
    total_submissions = await db.submissions.count_documents({})
    active_students = await db.users.count_documents({"role": "student"})
    active_teachers = await db.users.count_documents({"role": "teacher"})
    
    avg_ai = 0.0
    if total_submissions > 0:
        pipeline = [
            {"$group": {
                "_id": None,
                "avg_score": {"$avg": "$ai_probability"}
            }}
        ]
        cursor = db.submissions.aggregate(pipeline)
        result = await cursor.to_list(length=1)
        if result:
            avg_ai = round(result[0]["avg_score"], 1)
            
    # Mock system status
    import os
    import psutil
    cpu_percent = psutil.cpu_percent() if hasattr(psutil, 'cpu_percent') else 0.0
    ram_percent = psutil.virtual_memory().percent if hasattr(psutil, 'virtual_memory') else 0.0
    
    system_status = {
        "cpu_usage_pct": cpu_percent,
        "memory_usage_pct": ram_percent,
        "database_connected": True,
        "transformer_model_loaded": True
    }
    
    return {
        "total_users": total_users,
        "total_submissions": total_submissions,
        "active_students_count": active_students,
        "active_teachers_count": active_teachers,
        "average_ai_score_platform": avg_ai,
        "system_status": system_status
    }
