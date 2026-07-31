from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from bson import ObjectId
import os
from app.core.database import get_database
from app.core import security
from app.services.report_service import generate_pdf_report, generate_docx_report

router = APIRouter()

@router.get("/{submission_id}/pdf")
async def get_pdf_report(
    submission_id: str,
    db = Depends(get_database),
    current_user: dict = Depends(security.get_current_user)
):
    try:
        submission = await db.submissions.find_one({"_id": ObjectId(submission_id)})
    except Exception:
        submission = await db.submissions.find_one({"_id": submission_id})
        
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
        
    if submission.get("user_id") != current_user["id"] and current_user.get("role") not in ["teacher", "admin"]:
        raise HTTPException(status_code=403, detail="Not authorized to download this report.")
        
    # Serialize ID for report generator helper
    submission["id"] = submission_id
    
    # Generate PDF if not exists
    report_path = submission.get("report_path")
    if not report_path or not os.path.exists(report_path):
        report_path = generate_pdf_report(submission)
        try:
            await db.submissions.update_one(
                {"_id": ObjectId(submission_id)},
                {"$set": {"report_path": report_path}}
            )
        except Exception:
            await db.submissions.update_one(
                {"_id": submission_id},
                {"$set": {"report_path": report_path}}
            )
        
    filename = f"ScriptSense_Report_{submission_id}.pdf"
    return FileResponse(
        report_path,
        media_type="application/pdf",
        filename=filename
    )

@router.get("/{submission_id}/docx")
async def get_docx_report(
    submission_id: str,
    db = Depends(get_database),
    current_user: dict = Depends(security.get_current_user)
):
    try:
        submission = await db.submissions.find_one({"_id": ObjectId(submission_id)})
    except Exception:
        submission = await db.submissions.find_one({"_id": submission_id})
        
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
        
    if submission.get("user_id") != current_user["id"] and current_user.get("role") not in ["teacher", "admin"]:
        raise HTTPException(status_code=403, detail="Not authorized to download this report.")
        
    submission["id"] = submission_id
    
    # Always generate DOCX on demand
    try:
        report_path = generate_docx_report(submission)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DOCX generation failed: {str(e)}")
        
    filename = f"ScriptSense_Report_{submission_id}.docx"
    return FileResponse(
        report_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename
    )
