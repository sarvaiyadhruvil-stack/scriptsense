import asyncio
from datetime import datetime, timedelta
from app.core.config import settings
from app.core.security import get_password_hash
from app.core.database import connect_to_mongo, close_mongo_connection, get_database
from bson import ObjectId

async def seed_db():
    print(f"Connecting to database...")
    await connect_to_mongo()
    db = await get_database()
    
    # 1. Clear collections to ensure a clean slate
    await db.users.delete_many({})
    await db.submissions.delete_many({})
    await db.writing_profiles.delete_many({})
    
    print("Database cleared. Seeding fresh records...")
    
    # 2. Seed Users
    student_id = ObjectId()
    teacher_id = ObjectId()
    admin_id = ObjectId()
    
    users = [
        {
            "_id": student_id,
            "name": "Demo Student",
            "email": "student@example.com",
            "hashed_password": get_password_hash("Student@123"),
            "role": "student",
            "created_at": datetime.utcnow() - timedelta(days=10)
        },
        {
            "_id": teacher_id,
            "name": "Demo Teacher",
            "email": "teacher@example.com",
            "hashed_password": get_password_hash("Teacher@123"),
            "role": "teacher",
            "created_at": datetime.utcnow() - timedelta(days=10)
        },
        {
            "_id": admin_id,
            "name": "Demo Admin",
            "email": "admin@example.com",
            "hashed_password": get_password_hash("Admin@123"),
            "role": "admin",
            "created_at": datetime.utcnow() - timedelta(days=10)
        }
    ]
    
    await db.users.insert_many(users)
    print("Created demo credentials:")
    print("  Student: student@example.com / Student@123")
    print("  Teacher: teacher@example.com / Teacher@123")
    print("  Admin:   admin@example.com   / Admin@123")
    
    # 3. Seed Writing Profile for student
    profile_id = ObjectId()
    profile = {
        "_id": profile_id,
        "user_id": str(student_id),
        "samples": [
            {
                "text": "Human writing tends to be highly conversational, featuring inconsistent sentence length variations and informal syntax structures. I prefer crafting thoughts directly, combining metaphors and personal narratives.",
                "added_at": datetime.utcnow() - timedelta(days=8)
            },
            {
                "text": "When analyzing literature, the structural choices are of paramount importance. The author utilizes varying rhythms to generate specific emotional resonances in the reader's perspective.",
                "added_at": datetime.utcnow() - timedelta(days=7)
            }
        ],
        "avg_sentence_length": 15.4,
        "vocabulary_richness": 0.68,
        "style_metrics": {
            "stopword_ratio": 0.44,
            "sentence_length_std": 8.3
        },
        "tfidf_centroid": [0.0] * 500, # Mock centroid vector
        "vocabulary": ["human", "writing", "syntax", "literature", "structural", "paramount"],
        "updated_at": datetime.utcnow() - timedelta(days=7)
    }
    
    await db.writing_profiles.insert_one(profile)
    # Link to user
    await db.users.update_one({"_id": student_id}, {"$set": {"writing_profile_id": str(profile_id)}})
    print("Created writing profile for Demo Student.")
    
    # 4. Seed Submissions
    submissions = [
        # Submission 1: High AI Score
        {
            "user_id": str(student_id),
            "file_name": "ai_physics_essay.pdf",
            "file_type": "pdf",
            "file_size": 204850,
            "extracted_text": (
                "Furthermore, it is worth noting that quantum mechanics represents a complete paradigm shift. "
                "Moreover, additional variables must be leveraged to navigate the multifaceted landscape. "
                "In conclusion, these findings underscore the pivotal tapestry of modern astrophysics. "
                "As an AI language model, I cannot provide subjective interpretations, but the data is clear."
            ),
            "ai_probability": 86.4,
            "human_probability": 13.6,
            "confidence_level": "High",
            "reliability_score": 92,
            "explanations": [
                "Critical Warning: Direct prompt leakage identifier discovered ('as an ai language model').",
                "High density of common AI transitions (Furthermore, Moreover, In conclusion, paradigm shift).",
                "Uniform sentence length variance observed (StdDev: 1.2)."
            ],
            "prompt_leakage_flags": ["as an ai language model"],
            "sentence_analysis": [
                {
                    "sentence": "Furthermore, it is worth noting that quantum mechanics represents a complete paradigm shift.",
                    "ai_probability": 88.0,
                    "human_probability": 12.0,
                    "risk_level": "high",
                    "reasons": ["AI transition: 'Furthermore'", "AI transition: 'it is worth noting'"]
                },
                {
                    "sentence": "Moreover, additional variables must be leveraged to navigate the multifaceted landscape.",
                    "ai_probability": 82.0,
                    "human_probability": 18.0,
                    "risk_level": "high",
                    "reasons": ["AI transition: 'Moreover'"]
                },
                {
                    "sentence": "In conclusion, these findings underscore the pivotal tapestry of modern astrophysics.",
                    "ai_probability": 90.0,
                    "human_probability": 10.0,
                    "risk_level": "high",
                    "reasons": ["AI transition: 'In conclusion'"]
                },
                {
                    "sentence": "As an AI language model, I cannot provide subjective interpretations, but the data is clear.",
                    "ai_probability": 99.0,
                    "human_probability": 1.0,
                    "risk_level": "high",
                    "reasons": ["AI phrase: 'as an ai language model'"]
                }
            ],
            "model_scores": {
                "transformer_score": 92.5,
                "gpt2_perplexity_score": 85.0,
                "statistical_score": 80.0
            },
            "heatmap_data": [
                {
                    "paragraph_index": 0,
                    "text": (
                        "Furthermore, it is worth noting that quantum mechanics represents a complete paradigm shift. "
                        "Moreover, additional variables must be leveraged to navigate the multifaceted landscape. "
                        "In conclusion, these findings underscore the pivotal tapestry of modern astrophysics. "
                        "As an AI language model, I cannot provide subjective interpretations, but the data is clear."
                    ),
                    "ai_probability": 86.4,
                    "risk_level": "high",
                    "word_count": 52,
                    "sentence_count": 4
                }
            ],
            "created_at": datetime.utcnow() - timedelta(days=5)
        },
        # Submission 2: Low AI Score (Human)
        {
            "user_id": str(student_id),
            "file_name": "human_history_homework.docx",
            "file_type": "docx",
            "file_size": 15400,
            "extracted_text": (
                "Honestly, the French Revolution wasn't just about bread prices going crazy. "
                "It was a massive mess of angry peasants, greedy aristocrats, and philosopher guys writing pamphlets. "
                "You have to look at the tax system. It was completely broken. "
                "The rich didn't pay anything, while normal people starved."
            ),
            "ai_probability": 8.5,
            "human_probability": 91.5,
            "confidence_level": "Medium",
            "reliability_score": 75,
            "explanations": [
                "Linguistic properties show irregular structures (Burstiness: 6.4) matching human authenticity.",
                "Diverse vocabulary and organic transition patterns.",
                "No model artifacts or prompt leakages detected."
            ],
            "prompt_leakage_flags": [],
            "sentence_analysis": [
                {
                    "sentence": "Honestly, the French Revolution wasn't just about bread prices going crazy.",
                    "ai_probability": 5.0,
                    "human_probability": 95.0,
                    "risk_level": "low",
                    "reasons": ["Linguistic consistency"]
                },
                {
                    "sentence": "It was a massive mess of angry peasants, greedy aristocrats, and philosopher guys writing pamphlets.",
                    "ai_probability": 10.0,
                    "human_probability": 90.0,
                    "risk_level": "low",
                    "reasons": ["Linguistic consistency"]
                }
            ],
            "model_scores": {
                "transformer_score": 5.0,
                "gpt2_perplexity_score": 12.0,
                "statistical_score": 10.0
            },
            "heatmap_data": [
                {
                    "paragraph_index": 0,
                    "text": (
                        "Honestly, the French Revolution wasn't just about bread prices going crazy. "
                        "It was a massive mess of angry peasants, greedy aristocrats, and philosopher guys writing pamphlets. "
                        "You have to look at the tax system. It was completely broken. "
                        "The rich didn't pay anything, while normal people starved."
                    ),
                    "ai_probability": 8.5,
                    "risk_level": "low",
                    "word_count": 48,
                    "sentence_count": 4
                }
            ],
            "created_at": datetime.utcnow() - timedelta(days=2)
        },
        # Submission 3: Mixed AI Score
        {
            "user_id": str(student_id),
            "file_name": "mixed_economics_report.pdf",
            "file_type": "pdf",
            "file_size": 18200,
            "extracted_text": (
                "The basic principles of supply and demand dictate market equilibrium. "
                "I think the coolest part is how unpredictable people can be when they buy stuff. "
                "In conclusion, the overarching dynamic requires nuanced intervention."
            ),
            "ai_probability": 55.0,
            "human_probability": 45.0,
            "confidence_level": "Medium",
            "reliability_score": 60,
            "explanations": ["Mixed signals detected."],
            "prompt_leakage_flags": [],
            "sentence_analysis": [],
            "model_scores": {
                "transformer_score": 50.0,
                "gpt2_perplexity_score": 55.0,
                "statistical_score": 60.0
            },
            "heatmap_data": [],
            "created_at": datetime.utcnow() - timedelta(days=3)
        },
        # Submission 4: AI Assisted
        {
            "user_id": str(student_id),
            "file_name": "ai_assisted_essay.docx",
            "file_type": "docx",
            "file_size": 21000,
            "extracted_text": (
                "While the original premise is sound, moreover, we must delve deeper into the core issues. "
                "My personal opinion is that we should just ignore the minor details and focus on the big picture."
            ),
            "ai_probability": 40.0,
            "human_probability": 60.0,
            "confidence_level": "High",
            "reliability_score": 85,
            "explanations": ["AI polish over human ideas."],
            "prompt_leakage_flags": [],
            "sentence_analysis": [],
            "model_scores": {
                "transformer_score": 40.0,
                "gpt2_perplexity_score": 35.0,
                "statistical_score": 45.0
            },
            "heatmap_data": [],
            "created_at": datetime.utcnow() - timedelta(days=4)
        },
        # Submission 5: Completely Human
        {
            "user_id": str(student_id),
            "file_name": "creative_writing.txt",
            "file_type": "txt",
            "file_size": 5000,
            "extracted_text": (
                "The sky looked weird today, like a bruised plum or something. "
                "I walked down the street feeling pretty down about the whole situation. "
                "Who even knows what tomorrow brings? Probably just more rain."
            ),
            "ai_probability": 2.0,
            "human_probability": 98.0,
            "confidence_level": "High",
            "reliability_score": 90,
            "explanations": ["High burstiness, natural imperfections."],
            "prompt_leakage_flags": [],
            "sentence_analysis": [],
            "model_scores": {
                "transformer_score": 2.0,
                "gpt2_perplexity_score": 5.0,
                "statistical_score": 1.0
            },
            "heatmap_data": [],
            "created_at": datetime.utcnow() - timedelta(days=1)
        }
    ]
    
    await db.submissions.insert_many(submissions)
    print("Created mock submissions for the dashboards.")
    print("Seeding database complete!")
    await close_mongo_connection()

if __name__ == "__main__":
    asyncio.run(seed_db())
