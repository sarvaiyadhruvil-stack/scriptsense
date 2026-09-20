from __future__ import annotations

import json
import re
import secrets
import string
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import jwt
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, engine, get_db
from app.ml import citation_warnings, compare_style, detector, extract_document, word_count
from app.models import Assignment, Course, Enrollment, Paragraph, Review, Submission, User
from app.security import create_token, decode_token, hash_password, verify_password


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(pattern="^(student|teacher)$")


class Login(BaseModel):
    email: EmailStr
    password: str


class CourseCreate(BaseModel):
    name: str = Field(min_length=3, max_length=160)


class CourseJoin(BaseModel):
    code: str = Field(min_length=4, max_length=20)


class AssignmentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=5000)
    due_at: datetime | None = None


class ReviewCreate(BaseModel):
    decision: str = Field(pattern="^(no_concern|needs_clarification|integrity_concern)$")
    comment: str = Field(default="", max_length=5000)


oauth = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def current_user(token: str = Depends(oauth), db: Session = Depends(get_db)) -> User:
    error = HTTPException(status_code=401, detail="Invalid or expired authentication token.")
    try:
        user_id = int(decode_token(token).get("sub", ""))
    except (jwt.PyJWTError, ValueError, TypeError):
        raise error
    user = db.get(User, user_id)
    if user is None:
        raise error
    return user


def roles(*allowed: str):
    def dependency(user: User = Depends(current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(status_code=403, detail=f"This action requires: {', '.join(allowed)}.")
        return user
    return dependency


def user_data(user: User) -> dict:
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role, "created_at": user.created_at}


def course_access(course: Course | None, user: User, db: Session, manage: bool = False) -> Course:
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found.")
    if user.role == "admin":
        return course
    if user.role == "teacher":
        if course.teacher_id != user.id:
            raise HTTPException(status_code=403, detail="You do not manage this course.")
        return course
    if manage:
        raise HTTPException(status_code=403, detail="Only teachers can manage this course.")
    enrollment = db.scalar(select(Enrollment).where(Enrollment.course_id == course.id, Enrollment.student_id == user.id))
    if enrollment is None:
        raise HTTPException(status_code=403, detail="You are not enrolled in this course.")
    return course


def course_data(course: Course, user: User, db: Session) -> dict:
    return {
        "id": course.id,
        "name": course.name,
        "code": course.code,
        "teacher_id": course.teacher_id,
        "teacher_name": course.teacher.name,
        "student_count": int(db.scalar(select(func.count(Enrollment.id)).where(Enrollment.course_id == course.id)) or 0),
        "assignment_count": int(db.scalar(select(func.count(Assignment.id)).where(Assignment.course_id == course.id)) or 0),
        "created_at": course.created_at,
        "can_manage": user.role == "admin" or (user.role == "teacher" and course.teacher_id == user.id),
    }


def assignment_data(assignment: Assignment, user: User, db: Session) -> dict:
    latest = None
    if user.role == "student":
        latest = db.scalar(select(Submission).where(Submission.assignment_id == assignment.id, Submission.student_id == user.id).order_by(Submission.submitted_at.desc()))
    return {
        "id": assignment.id,
        "course_id": assignment.course_id,
        "title": assignment.title,
        "description": assignment.description,
        "due_at": assignment.due_at,
        "created_at": assignment.created_at,
        "submission_count": int(db.scalar(select(func.count(Submission.id)).where(Submission.assignment_id == assignment.id)) or 0),
        "user_submission_id": latest.id if latest else None,
    }


def submission_data(item: Submission) -> dict:
    return {
        "id": item.id,
        "assignment_id": item.assignment_id,
        "assignment_title": item.assignment.title,
        "course_id": item.assignment.course.id,
        "course_name": item.assignment.course.name,
        "student_id": item.student_id,
        "student_name": item.student.name,
        "original_filename": item.original_filename,
        "word_count": item.word_count,
        "ai_likelihood": item.ai_likelihood,
        "confidence": item.confidence,
        "detector_method": item.method,
        "model_version": item.model_version,
        "style_consistency": item.style_consistency,
        "submitted_at": item.submitted_at,
    }


def submission_access(item: Submission | None, user: User) -> Submission:
    if item is None:
        raise HTTPException(status_code=404, detail="Submission not found.")
    if user.role == "admin" or (user.role == "teacher" and item.assignment.course.teacher_id == user.id) or (user.role == "student" and item.student_id == user.id):
        return item
    raise HTTPException(status_code=403, detail="You cannot access this submission.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.model_path.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version="2.0.0",
    description="Academic writing analysis with paragraph screening, writing history, citation checks, and teacher review.",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.get("/")
def root() -> dict:
    return {"name": settings.app_name, "version": "2.0.0", "docs": "/docs"}


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "environment": settings.environment}


@app.post("/api/auth/register", status_code=201)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> dict:
    email = payload.email.lower().strip()
    if db.scalar(select(User).where(func.lower(User.email) == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password), role=payload.role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": create_token(user.id, user.role), "token_type": "bearer", "user": user_data(user)}


@app.post("/api/auth/login")
def login(payload: Login, db: Session = Depends(get_db)) -> dict:
    user = db.scalar(select(User).where(func.lower(User.email) == payload.email.lower().strip()))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    return {"access_token": create_token(user.id, user.role), "token_type": "bearer", "user": user_data(user)}


@app.get("/api/auth/me")
def me(user: User = Depends(current_user)) -> dict:
    return user_data(user)


@app.get("/api/courses")
def list_courses(user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[dict]:
    if user.role == "teacher":
        items = db.scalars(select(Course).where(Course.teacher_id == user.id).order_by(Course.created_at.desc())).all()
    elif user.role == "student":
        items = db.scalars(select(Course).join(Enrollment).where(Enrollment.student_id == user.id).order_by(Course.created_at.desc())).all()
    else:
        items = db.scalars(select(Course).order_by(Course.created_at.desc())).all()
    return [course_data(item, user, db) for item in items]


@app.post("/api/courses", status_code=201)
def create_course(payload: CourseCreate, user: User = Depends(roles("teacher", "admin")), db: Session = Depends(get_db)) -> dict:
    alphabet = string.ascii_uppercase + string.digits
    code = ""
    for _ in range(20):
        candidate = "".join(secrets.choice(alphabet) for _ in range(7))
        if db.scalar(select(Course).where(Course.code == candidate)) is None:
            code = candidate
            break
    if not code:
        raise HTTPException(status_code=500, detail="Could not create a course code.")
    item = Course(name=payload.name.strip(), code=code, teacher_id=user.id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return course_data(item, user, db)


@app.post("/api/courses/join")
def join_course(payload: CourseJoin, user: User = Depends(roles("student")), db: Session = Depends(get_db)) -> dict:
    item = db.scalar(select(Course).where(func.upper(Course.code) == payload.code.strip().upper()))
    if item is None:
        raise HTTPException(status_code=404, detail="No course was found for that code.")
    exists = db.scalar(select(Enrollment).where(Enrollment.course_id == item.id, Enrollment.student_id == user.id))
    if exists is None:
        db.add(Enrollment(course_id=item.id, student_id=user.id))
        db.commit()
    return course_data(item, user, db)


@app.get("/api/courses/{course_id}")
def get_course(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    item = course_access(db.get(Course, course_id), user, db)
    result = course_data(item, user, db)
    result["students"] = []
    if result["can_manage"]:
        rows = db.execute(select(User.id, User.name, User.email).join(Enrollment, Enrollment.student_id == User.id).where(Enrollment.course_id == item.id).order_by(User.name)).all()
        result["students"] = [dict(row._mapping) for row in rows]
    return result


@app.get("/api/courses/{course_id}/assignments")
def list_assignments(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[dict]:
    course_access(db.get(Course, course_id), user, db)
    items = db.scalars(select(Assignment).where(Assignment.course_id == course_id).order_by(Assignment.created_at.desc())).all()
    return [assignment_data(item, user, db) for item in items]


@app.post("/api/courses/{course_id}/assignments", status_code=201)
def create_assignment(course_id: int, payload: AssignmentCreate, user: User = Depends(roles("teacher", "admin")), db: Session = Depends(get_db)) -> dict:
    course_access(db.get(Course, course_id), user, db, manage=True)
    item = Assignment(course_id=course_id, title=payload.title.strip(), description=payload.description.strip(), due_at=payload.due_at)
    db.add(item)
    db.commit()
    db.refresh(item)
    return assignment_data(item, user, db)


@app.get("/api/assignments/{assignment_id}")
def get_assignment(assignment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    item = db.get(Assignment, assignment_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    course_access(item.course, user, db)
    result = assignment_data(item, user, db)
    result["course"] = {"id": item.course.id, "name": item.course.name, "code": item.course.code}
    query = select(Submission).where(Submission.assignment_id == item.id).order_by(Submission.submitted_at.desc())
    if user.role == "student":
        query = query.where(Submission.student_id == user.id)
    submissions = db.scalars(query).all()
    result["submissions"] = [
        {
            "id": submission.id,
            "student_id": submission.student_id,
            "student_name": submission.student.name,
            "original_filename": submission.original_filename,
            "word_count": submission.word_count,
            "ai_likelihood": submission.ai_likelihood,
            "confidence": submission.confidence,
            "detector_method": submission.method,
            "submitted_at": submission.submitted_at,
            "review_decision": submission.review.decision if submission.review else "not_reviewed",
        }
        for submission in submissions
    ]
    return result


@app.post("/api/assignments/{assignment_id}/submissions", status_code=201)
async def upload_submission(assignment_id: int, file: UploadFile = File(...), user: User = Depends(roles("student")), db: Session = Depends(get_db)) -> dict:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    if db.scalar(select(Enrollment).where(Enrollment.course_id == assignment.course_id, Enrollment.student_id == user.id)) is None:
        raise HTTPException(status_code=403, detail="You are not enrolled in this course.")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(data) > settings.max_file_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds the {settings.max_file_size_mb} MB limit.")
    filename = file.filename or "submission.txt"
    try:
        text = extract_document(filename, data)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).name)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    stored = settings.upload_dir / f"{uuid.uuid4().hex}_{safe}"
    stored.write_bytes(data)
    analysis = detector.analyze(text)
    previous = list(db.scalars(select(Submission.extracted_text).where(Submission.student_id == user.id).order_by(Submission.submitted_at.desc()).limit(5)).all())
    consistency, style_reasons = compare_style(text, previous)
    item = Submission(
        assignment_id=assignment.id,
        student_id=user.id,
        original_filename=filename,
        stored_path=str(stored),
        extracted_text=text,
        word_count=word_count(text),
        ai_likelihood=analysis["ai_likelihood"],
        confidence=analysis["confidence"],
        method=analysis["method"],
        model_version=analysis["model_version"],
        style_consistency=consistency,
        style_reasons_json=json.dumps(style_reasons),
        citation_warnings_json=json.dumps(citation_warnings(text)),
    )
    db.add(item)
    db.flush()
    for paragraph in analysis["paragraphs"]:
        db.add(Paragraph(
            submission_id=item.id,
            position=paragraph["position"],
            text=paragraph["text"],
            word_count=paragraph["word_count"],
            ai_likelihood=paragraph["ai_likelihood"],
            risk_level=paragraph["risk_level"],
            reasons_json=json.dumps(paragraph["reasons"]),
        ))
    db.commit()
    db.refresh(item)
    return {"submission": submission_data(item)}


@app.get("/api/submissions/{submission_id}")
def get_submission(submission_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    item = submission_access(db.get(Submission, submission_id), user)
    review = None
    if item.review:
        review = {"decision": item.review.decision, "comment": item.review.comment, "teacher_name": item.review.teacher.name, "reviewed_at": item.review.reviewed_at}
    score = item.ai_likelihood if item.ai_likelihood is not None else 0.5
    return {
        "submission": submission_data(item),
        "risk_level": detector.risk(score),
        "paragraphs": [
            {
                "position": paragraph.position,
                "text": paragraph.text,
                "word_count": paragraph.word_count,
                "ai_likelihood": paragraph.ai_likelihood,
                "risk_level": paragraph.risk_level,
                "reasons": json.loads(paragraph.reasons_json or "[]"),
            }
            for paragraph in item.paragraphs
        ],
        "citation_warnings": json.loads(item.citation_warnings_json or "[]"),
        "style_shift_reasons": json.loads(item.style_reasons_json or "[]"),
        "review": review,
        "disclaimer": "This probability is a screening signal, not proof of misconduct or attribution to a specific AI provider. Human review is required.",
    }


@app.post("/api/submissions/{submission_id}/review")
def review_submission(submission_id: int, payload: ReviewCreate, user: User = Depends(roles("teacher", "admin")), db: Session = Depends(get_db)) -> dict:
    item = db.get(Submission, submission_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Submission not found.")
    if user.role != "admin" and item.assignment.course.teacher_id != user.id:
        raise HTTPException(status_code=403, detail="You do not manage this course.")
    review = item.review or Review(submission_id=item.id, teacher_id=user.id)
    if item.review is None:
        db.add(review)
    review.teacher_id = user.id
    review.decision = payload.decision
    review.comment = payload.comment.strip()
    review.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(review)
    return {"decision": review.decision, "comment": review.comment, "teacher_name": user.name, "reviewed_at": review.reviewed_at}


@app.get("/api/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    if user.role == "teacher":
        course_ids = list(db.scalars(select(Course.id).where(Course.teacher_id == user.id)).all())
        assignment_ids = list(db.scalars(select(Assignment.id).where(Assignment.course_id.in_(course_ids))).all()) if course_ids else []
        query = select(Submission).where(Submission.assignment_id.in_(assignment_ids)) if assignment_ids else select(Submission).where(False)
        recent = db.scalars(query.order_by(Submission.submitted_at.desc()).limit(8)).all()
        total = int(db.scalar(select(func.count()).select_from(query.subquery())) or 0)
        pending = int(db.scalar(select(func.count(Submission.id)).outerjoin(Review).where(Submission.assignment_id.in_(assignment_ids), Review.id.is_(None))) or 0) if assignment_ids else 0
        stats = {"courses": len(course_ids), "assignments": len(assignment_ids), "submissions": total, "pending_reviews": pending}
    elif user.role == "student":
        course_ids = list(db.scalars(select(Enrollment.course_id).where(Enrollment.student_id == user.id)).all())
        recent = db.scalars(select(Submission).where(Submission.student_id == user.id).order_by(Submission.submitted_at.desc()).limit(8)).all()
        stats = {
            "courses": len(course_ids),
            "assignments": int(db.scalar(select(func.count(Assignment.id)).where(Assignment.course_id.in_(course_ids))) or 0) if course_ids else 0,
            "submissions": int(db.scalar(select(func.count(Submission.id)).where(Submission.student_id == user.id)) or 0),
            "reviewed": int(db.scalar(select(func.count(Review.id)).join(Submission).where(Submission.student_id == user.id)) or 0),
        }
    else:
        recent = db.scalars(select(Submission).order_by(Submission.submitted_at.desc()).limit(8)).all()
        stats = {"users": int(db.scalar(select(func.count(User.id))) or 0), "courses": int(db.scalar(select(func.count(Course.id))) or 0), "assignments": int(db.scalar(select(func.count(Assignment.id))) or 0), "submissions": int(db.scalar(select(func.count(Submission.id))) or 0)}
    return {
        "role": user.role,
        "stats": stats,
        "recent_submissions": [
            {
                "id": item.id,
                "student_name": item.student.name,
                "assignment_title": item.assignment.title,
                "course_name": item.assignment.course.name,
                "ai_likelihood": item.ai_likelihood,
                "confidence": item.confidence,
                "detector_method": item.method,
                "submitted_at": item.submitted_at,
                "review_decision": item.review.decision if item.review else "not_reviewed",
            }
            for item in recent
        ],
    }


@app.get("/api/system/model-status")
def model_status() -> dict:
    return detector.status()
