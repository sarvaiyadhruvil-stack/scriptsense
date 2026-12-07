import os
from datetime import datetime
from bson import ObjectId
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from app.core.database import get_database
from app.schemas import schemas
from app.core import security
from app.core.config import settings
from app.services.file_service import validate_file, save_upload_file, delete_file
from app.services.pdf_service import extract_text_from_pdf
from app.services.ocr_service import extract_text_from_image
from app.services.detection_service import run_hybrid_detection
from app.services.report_service import generate_pdf_report
from app.utils.helpers import serialize_mongo_doc
from typing import List

router = APIRouter()

@router.post("/analyze", deprecated=True)
async def analyze_file(
    file: UploadFile = File(...),
    db = Depends(get_database),
    current_user: dict = Depends(security.get_current_user)
):
    # Retired: the legacy heuristic/ensemble analyzer is replaced by the trained,
    # calibrated model served at /api/v2. Clients must use the two-step v2 flow:
    #   POST /api/v2/documents  ->  POST /api/v2/documents/{id}/ai-analysis
    raise HTTPException(
        status_code=410,
        detail={
            "code": "ENDPOINT_RETIRED",
            "message": "This endpoint has been retired. Use POST /api/v2/documents then "
                       "POST /api/v2/documents/{document_id}/ai-analysis.",
        },
    )
    # --- unreachable legacy implementation retained below for reference only ---
    ext = await validate_file(file)
    
    file_path = os.path.join(settings.UPLOAD_DIR, file.filename)
    await save_upload_file(file, file_path)
    file_size = os.path.getsize(file_path)

    if file_size > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        delete_file(file_path)
        from app.core.exceptions import ScriptSenseError
        raise ScriptSenseError(f"File too large. Max {settings.MAX_FILE_SIZE_MB}MB.", code="FILE_TOO_LARGE")

    # 1. Extract Text
    ocr_confidence = 1.0
    try:
        if ext == "pdf":
            text = extract_text_from_pdf(file_path)
        else:
            text = extract_text_from_image(file_path)
            ocr_confidence = 0.85
    except Exception as e:
        delete_file(file_path)
        from app.core.exceptions import ScriptSenseError
        raise ScriptSenseError(f"Text extraction failed: {str(e)}", code="PDF_EXTRACTION_FAILED" if ext == "pdf" else "OCR_FAILED")

    if not text.strip():
        delete_file(file_path)
        from app.core.exceptions import ScriptSenseError
        raise ScriptSenseError("Document contains no readable text.", code="FILE_EMPTY")
        
    if len(text.strip()) < 200:
        delete_file(file_path)
        from app.core.exceptions import ScriptSenseError
        raise ScriptSenseError("Text is too short for reliable analysis. Minimum 200 characters required.", code="TEXT_TOO_SHORT")

    # 2. Get student's writing profile
    writing_profile = await db.writing_profiles.find_one({"user_id": current_user["id"]})

    # 3. Analyze text via Hybrid Scorer
    try:
        analysis_result = await run_hybrid_detection(
            text=text,
            ocr_confidence=ocr_confidence,
            writing_profile=writing_profile
        )
    except Exception as e:
        delete_file(file_path)
        from app.core.exceptions import ScriptSenseError
        raise ScriptSenseError(f"AI Detection engine error: {str(e)}", code="MODEL_LOAD_FAILED", status_code=500)

    # 4. Save to Database
    submission = {
        "user_id": current_user["id"],
        "file_name": file.filename,
        "file_type": ext,
        "file_size": file_size,
        "extracted_text": text,
        "ai_probability": analysis_result["ai_probability"],
        "human_probability": analysis_result["human_authenticity_score"],
        "confidence_level": analysis_result["confidence_level"],
        "reliability_score": analysis_result["reliability_score"],
        "explanations": analysis_result["explainability_reasons"],
        "prompt_leakage_flags": analysis_result["prompt_leakage_flags"],
        "sentence_analysis": analysis_result["sentence_analysis"],
        "model_scores": analysis_result["model_scores"],
        "heatmap_data": analysis_result["heatmap_data"],
        "mixed_label": analysis_result.get("mixed_label", "Unknown"),
        
        # New pipeline fields
        "tier": analysis_result.get("tier"),
        "fallback": analysis_result.get("fallback"),
        "document_score": analysis_result.get("document_score"),
        "peak_score": analysis_result.get("peak_score"),
        "localized_flag": analysis_result.get("localized_flag"),
        "xai": analysis_result.get("xai"),
        
        "created_at": datetime.utcnow()
    }
    
    result = await db.submissions.insert_one(submission)
    submission_id = str(result.inserted_id)
    submission["id"] = submission_id
    
    try:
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
    except Exception as pdf_err:
        print(f"Failed to generate PDF report: {pdf_err}")

    return schemas.SubmissionResult(
        submission_id=submission_id,
        file_name=submission["file_name"],
        ai_probability=submission["ai_probability"],
        human_probability=submission["human_probability"],
        confidence_level=submission["confidence_level"],
        reliability_score=submission["reliability_score"],
        explanations=submission["explanations"],
        prompt_leakage_flags=submission["prompt_leakage_flags"],
        sentence_analysis=[schemas.SentenceAnalysis(**sa) for sa in submission["sentence_analysis"]],
        model_scores=schemas.ModelScores(**submission["model_scores"]),
        mixed_label=submission["mixed_label"],
        heatmap_data=submission["heatmap_data"],
        
        # New pipeline fields
        tier=submission["tier"],
        fallback=submission["fallback"],
        document_score=submission["document_score"],
        peak_score=submission["peak_score"],
        localized_flag=submission["localized_flag"],
        xai=submission["xai"]
    )

@router.get("/my", response_model=List[schemas.SubmissionHistoryResponse])
async def get_my_submissions(
    db = Depends(get_database),
    current_user: dict = Depends(security.get_current_user)
):
    cursor = db.submissions.find({"user_id": current_user["id"]}).sort("created_at", -1)
    results = await cursor.to_list(length=100)
    
    submissions = []
    for doc in results:
        submissions.append(schemas.SubmissionHistoryResponse(
            id=str(doc["_id"]),
            file_name=doc.get("file_name", "Unknown"),
            ai_probability=doc.get("ai_probability", 0.0),
            human_probability=doc.get("human_probability", 100.0),
            confidence_level=doc.get("confidence_level", "Medium"),
            created_at=doc.get("created_at")
        ))
    return submissions

@router.get("/{submission_id}", response_model=schemas.SubmissionResult)
async def get_submission(
    submission_id: str,
    db = Depends(get_database),
    current_user: dict = Depends(security.get_current_user)
):
    try:
        doc = await db.submissions.find_one({"_id": ObjectId(submission_id)})
    except Exception:
        doc = await db.submissions.find_one({"_id": submission_id})
        
    if not doc:
        raise HTTPException(status_code=404, detail="Submission not found")
        
    if doc.get("user_id") != current_user["id"] and current_user.get("role") not in ["teacher", "admin"]:
        raise HTTPException(status_code=403, detail="Not authorized to view this analysis.")
        
    return schemas.SubmissionResult(
        submission_id=str(doc["_id"]),
        file_name=doc.get("file_name", "Unknown"),
        ai_probability=doc.get("ai_probability", 0.0),
        human_probability=doc.get("human_probability", 100.0),
        confidence_level=doc.get("confidence_level", "Medium"),
        reliability_score=doc.get("reliability_score", 50),
        explanations=doc.get("explanations", []),
        prompt_leakage_flags=doc.get("prompt_leakage_flags", []),
        sentence_analysis=[schemas.SentenceAnalysis(**sa) for sa in doc.get("sentence_analysis", [])],
        model_scores=schemas.ModelScores(**doc.get("model_scores", {
            "transformer_score": 50.0,
            "gpt2_perplexity_score": 50.0,
            "statistical_score": 50.0
        })),
        mixed_label=doc.get("mixed_label", "Unknown"),
        heatmap_data=doc.get("heatmap_data", []),
        
        # New pipeline fields
        tier=doc.get("tier"),
        fallback=doc.get("fallback"),
        document_score=doc.get("document_score"),
        peak_score=doc.get("peak_score"),
        localized_flag=doc.get("localized_flag"),
        xai=doc.get("xai")
    )
