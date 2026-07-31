from fastapi import APIRouter, Depends, HTTPException, Body
from app.core.database import get_database
from app.schemas import schemas
from app.core import security
from app.services.fingerprint_service import train_writing_profile
from app.utils.helpers import serialize_mongo_doc
from datetime import datetime
from bson import ObjectId

router = APIRouter()
student_dependency = Depends(security.get_student)

@router.post("/upload", response_model=schemas.WritingProfileResponse, dependencies=[student_dependency])
async def add_writing_sample(
    sample_text: str = Body(..., embed=True),
    db = Depends(get_database),
    current_user: dict = Depends(security.get_current_user)
):
    user_id = current_user["id"]
    if len(sample_text.split()) < 100:
        raise HTTPException(
            status_code=400,
            detail="Writing sample is too short. Please submit at least 100 words to ensure style fingerprinting accuracy."
        )
        
    # Get existing profile
    profile = await db.writing_profiles.find_one({"user_id": user_id})
    if not profile:
        profile = {
            "user_id": user_id,
            "samples": [],
            "created_at": datetime.utcnow()
        }
        
    # Add new sample
    profile["samples"].append({
        "text": sample_text,
        "added_at": datetime.utcnow()
    })
    
    # Train centroid style signature
    all_sample_texts = [s["text"] for s in profile["samples"]]
    training_results = train_writing_profile(all_sample_texts)
    
    profile.update({
        "avg_sentence_length": training_results["avg_sentence_length"],
        "vocabulary_richness": training_results["vocabulary_richness"],
        "style_metrics": training_results["style_metrics"],
        "tfidf_centroid": training_results["tfidf_centroid"],
        "vocabulary": training_results["vocabulary"],
        "updated_at": datetime.utcnow()
    })
    
    if "_id" in profile:
        await db.writing_profiles.replace_one({"_id": profile["_id"]}, profile)
    else:
        result = await db.writing_profiles.insert_one(profile)
        profile["_id"] = result.inserted_id
        # Update user's profile reference
        await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"writing_profile_id": str(result.inserted_id)}}
        )
        
    return schemas.WritingProfileResponse(
        id=str(profile["_id"]),
        user_id=str(profile["user_id"]),
        sample_count=len(profile["samples"]),
        avg_sentence_length=profile["avg_sentence_length"],
        vocabulary_richness=profile["vocabulary_richness"],
        style_metrics=profile["style_metrics"],
        updated_at=profile["updated_at"]
    )

@router.get("", response_model=schemas.WritingProfileResponse, dependencies=[student_dependency])
async def get_my_profile(
    db = Depends(get_database),
    current_user: dict = Depends(security.get_current_user)
):
    profile = await db.writing_profiles.find_one({"user_id": current_user["id"]})
    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Writing profile has not been initialized. Please upload style samples first."
        )
    return schemas.WritingProfileResponse(
        id=str(profile["_id"]),
        user_id=str(profile["user_id"]),
        sample_count=len(profile.get("samples", [])),
        avg_sentence_length=profile.get("avg_sentence_length", 0.0),
        vocabulary_richness=profile.get("vocabulary_richness", 0.0),
        style_metrics=profile.get("style_metrics", {}),
        updated_at=profile.get("updated_at")
    )

@router.post("/reset", dependencies=[student_dependency])
async def reset_writing_profile(
    db = Depends(get_database),
    current_user: dict = Depends(security.get_current_user)
):
    user_id = current_user["id"]
    await db.writing_profiles.delete_one({"user_id": user_id})
    await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$unset": {"writing_profile_id": ""}}
    )
    return {"message": "Writing style profile successfully cleared."}
