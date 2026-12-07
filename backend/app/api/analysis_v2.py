"""ScriptSense v2 API: document upload/parse and AI-writing analysis backed by the trained
model in ml/. AI and similarity reports are stored and served separately.

Access: a document and its reports are visible only to their owner (and admins). Teacher
access needs a class/enrolment model that does not exist yet, so it is deliberately not granted.
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from app.core import security
from app.core.config import settings
from app.core.database import get_database
from app.services.document_extraction import ExtractionError, extract

ML_DIR = Path(__file__).resolve().parents[3] / "ml"
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

router = APIRouter()

ALLOWED = {"pdf", "docx", "txt", "png", "jpg", "jpeg"}
MAGIC = {"pdf": [b"%PDF"], "docx": [b"PK\x03\x04"], "png": [b"\x89PNG\r\n\x1a\n"],
         "jpg": [b"\xff\xd8\xff"], "jpeg": [b"\xff\xd8\xff"]}
TMP_DIR = Path(settings.UPLOAD_DIR) / "tmp"


def _err(status: int, code: str, msg: str):
    return HTTPException(status_code=status, detail={"code": code, "message": msg})


@lru_cache(maxsize=1)
def get_analyzer():
    if not settings.SCRIPTSENSE_MODEL_DIR:
        raise _err(503, "MODEL_NOT_AVAILABLE", "No trained, calibrated AI-writing model is configured.")
    from scriptsense_ml.inference.service import AIWritingAnalyzer, ModelNotReadyError
    try:
        return AIWritingAnalyzer(Path(settings.SCRIPTSENSE_MODEL_DIR))
    except ModelNotReadyError as exc:
        raise _err(503, "MODEL_NOT_AVAILABLE", str(exc))


def _ocr(path: str) -> str:
    from app.services.ocr_service import extract_text_from_image
    return extract_text_from_image(path)


async def _save_upload(file: UploadFile) -> tuple[Path, str, int]:
    """Stream to a random server-side name; abort as soon as the size limit is exceeded."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    dest = TMP_DIR / uuid.uuid4().hex
    limit = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    h, size = hashlib.sha256(), 0
    try:
        with open(dest, "wb") as out:
            while chunk := await file.read(1 << 20):
                size += len(chunk)
                if size > limit:
                    raise _err(413, "FILE_TOO_LARGE", f"Max {settings.MAX_FILE_SIZE_MB} MB.")
                h.update(chunk)
                out.write(chunk)
    except BaseException:
        dest.unlink(missing_ok=True)
        raise
    return dest, h.hexdigest(), size


def _check_type(filename: str, head: bytes) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED:
        raise _err(400, "FILE_TYPE_NOT_ALLOWED", f"Allowed types: {', '.join(sorted(ALLOWED))}")
    if ext == "txt":
        if b"\x00" in head:
            raise _err(400, "FILE_CORRUPTED", "Text file contains binary data.")
    elif not any(head.startswith(m) for m in MAGIC[ext]):
        raise _err(400, "FILE_CORRUPTED", "File content does not match its extension.")
    return ext


def _owner_check(doc: dict | None, user: dict) -> dict:
    if not doc:
        raise _err(404, "NOT_FOUND", "Document not found.")
    if doc["owner_id"] != user["id"] and user.get("role") != "admin":
        raise _err(404, "NOT_FOUND", "Document not found.")  # do not reveal existence
    return doc


def _public_doc(doc: dict) -> dict:
    return {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in doc.items()
            if k not in ("text", "_id", "owner_id")} | {"document_id": doc["_id"]}


@router.post("/documents")
async def upload_document(file: UploadFile = File(...), db=Depends(get_database),
                          user: dict = Depends(security.get_current_user)):
    head = await file.read(16)
    await file.seek(0)
    ext = _check_type(file.filename or "", head)
    path, sha, size = await _save_upload(file)
    try:
        parsed = await asyncio.wait_for(run_in_threadpool(extract, str(path), ext, _ocr),
                                        timeout=settings.EXTRACTION_TIMEOUT_SECONDS)
    except asyncio.TimeoutError:
        raise _err(422, "EXTRACTION_TIMEOUT", "Document parsing timed out.")
    except ExtractionError as exc:
        raise _err(422, "EXTRACTION_FAILED", str(exc))
    except Exception as exc:
        raise _err(422, "EXTRACTION_FAILED", f"Could not parse document ({type(exc).__name__}).")
    finally:
        path.unlink(missing_ok=True)  # the original upload is never retained
    if not parsed.text.strip():
        raise _err(422, "FILE_EMPTY", "No readable text found.")
    now = datetime.now(timezone.utc)
    doc = {
        "_id": uuid.uuid4().hex, "owner_id": user["id"],
        "filename": os.path.basename(file.filename or "")[:200], "file_type": ext, "file_size": size,
        "sha256": sha, "text": parsed.text, "page_starts": parsed.page_starts,
        "extraction_method": parsed.method, "ocr_pages": parsed.ocr_pages, "warnings": parsed.warnings,
        "word_count": len(parsed.text.split()), "created_at": now,
        "expires_at": now + timedelta(days=settings.DOCUMENT_RETENTION_DAYS),
    }
    await db.documents_v2.insert_one(doc)
    return _public_doc(doc)


@router.get("/documents")
async def list_documents(db=Depends(get_database), user: dict = Depends(security.get_current_user)):
    docs = await db.documents_v2.find({"owner_id": user["id"]}).sort("created_at", -1).to_list(200)
    return [_public_doc(d) for d in docs]


@router.get("/documents/{document_id}")
async def get_document(document_id: str, db=Depends(get_database), user: dict = Depends(security.get_current_user)):
    doc = _owner_check(await db.documents_v2.find_one({"_id": document_id}), user)
    return _public_doc(doc) | {"text": doc["text"]}


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str, db=Depends(get_database), user: dict = Depends(security.get_current_user)):
    _owner_check(await db.documents_v2.find_one({"_id": document_id}), user)
    await db.ai_reports_v2.delete_many({"document_id": document_id})
    await db.similarity_reports_v2.delete_many({"document_id": document_id})
    await db.documents_v2.delete_one({"_id": document_id})
    return {"deleted": document_id}


@router.post("/documents/{document_id}/ai-analysis")
async def run_ai_analysis(document_id: str, db=Depends(get_database), user: dict = Depends(security.get_current_user)):
    doc = _owner_check(await db.documents_v2.find_one({"_id": document_id}), user)
    analyzer = get_analyzer()
    try:
        result = await run_in_threadpool(analyzer.analyze, doc["text"], doc["page_starts"], document_id)
    except Exception as exc:
        result = {"document_id": document_id, "model_version": analyzer.model_version, "status": "failed",
                  "error": type(exc).__name__, "segments": [], "limitations": []}
    report = {"_id": uuid.uuid4().hex, "owner_id": doc["owner_id"], "document_id": document_id,
              "created_at": datetime.now(timezone.utc), **result}
    await db.ai_reports_v2.insert_one(report)
    return _public_report(report)


@router.get("/documents/{document_id}/ai-analysis")
async def get_ai_analysis(document_id: str, db=Depends(get_database), user: dict = Depends(security.get_current_user)):
    _owner_check(await db.documents_v2.find_one({"_id": document_id}), user)
    reports = await db.ai_reports_v2.find({"document_id": document_id}).sort("created_at", -1).to_list(1)
    if not reports:
        raise _err(404, "NOT_FOUND", "No AI analysis has been run for this document.")
    return _public_report(reports[0])


def _public_report(r: dict) -> dict:
    out = {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in r.items() if k not in ("_id", "owner_id")}
    out["report_id"] = r["_id"]
    return out


async def purge_expired(db) -> int:
    """Delete documents (and their reports) past their retention date."""
    now = datetime.now(timezone.utc)
    expired = [d for d in await db.documents_v2.find({}).to_list(None)
               if d.get("expires_at") and _aware(d["expires_at"]) < now]
    for d in expired:
        await db.ai_reports_v2.delete_many({"document_id": d["_id"]})
        await db.similarity_reports_v2.delete_many({"document_id": d["_id"]})
        await db.documents_v2.delete_one({"_id": d["_id"]})
    return len(expired)


def _aware(dt):
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
