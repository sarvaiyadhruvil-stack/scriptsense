from fastapi import APIRouter, Depends, HTTPException, status
from app.core.database import get_database
from app.schemas import schemas
from app.core import security
from app.services.analytics_service import get_admin_dashboard_stats
from app.utils.helpers import serialize_mongo_doc
from bson import ObjectId
from typing import List

router = APIRouter()
admin_dependency = Depends(security.get_admin)

@router.get("/dashboard", response_model=schemas.AdminDashboardStats, dependencies=[admin_dependency])
async def admin_dashboard(db = Depends(get_database)):
    stats = await get_admin_dashboard_stats(db)
    return stats

@router.get("/users", response_model=List[schemas.UserResponse], dependencies=[admin_dependency])
async def list_users(db = Depends(get_database)):
    cursor = db.users.find({}).sort("created_at", -1)
    users = await cursor.to_list(length=100)
    return [serialize_mongo_doc(u) for u in users]

@router.delete("/users/{user_id}", dependencies=[admin_dependency])
async def delete_user(user_id: str, db = Depends(get_database)):
    try:
        res = await db.users.delete_one({"_id": ObjectId(user_id)})
    except Exception:
        res = await db.users.delete_one({"_id": user_id})
        
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
        
    # Clean up their submissions
    await db.submissions.delete_many({"user_id": user_id})
    await db.writing_profiles.delete_one({"user_id": user_id})
    
    return {"message": "User and associated records successfully deleted."}
