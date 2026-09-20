from fastapi import APIRouter, Depends, HTTPException, status
from app.core.database import get_database
from app.schemas import schemas
from app.core import security
from app.services.analytics_service import (
    get_teacher_dashboard_stats,
    get_student_submission_summary,
    get_student_details
)
from typing import List

router = APIRouter()

# Enforce role checks at the router/dependency level
teacher_dependency = Depends(security.get_teacher)

@router.get("/dashboard", response_model=schemas.TeacherDashboardStats, dependencies=[teacher_dependency])
async def teacher_dashboard(db = Depends(get_database)):
    stats = await get_teacher_dashboard_stats(db)
    return stats

@router.get("/submissions", response_model=List[schemas.StudentSubmissionSummary], dependencies=[teacher_dependency])
async def teacher_submissions(db = Depends(get_database)):
    summaries = await get_student_submission_summary(db)
    return summaries

@router.get("/students/{student_id}", response_model=schemas.StudentDetailsResponse, dependencies=[teacher_dependency])
async def teacher_student_details(student_id: str, db = Depends(get_database)):
    details = await get_student_details(student_id, db)
    if not details:
        raise HTTPException(status_code=404, detail="Student not found or has no profile.")
    return details
