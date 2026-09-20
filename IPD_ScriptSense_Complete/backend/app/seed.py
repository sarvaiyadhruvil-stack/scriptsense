from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.ml import citation_warnings, compare_style, detector, word_count
from app.models import Assignment, Course, Enrollment, Paragraph, Submission, User
from app.security import hash_password

SAMPLES = [
    """During our database laboratory, I initially assumed indexing would improve every query. That assumption was wrong. I tested the same SELECT statement on a small table and then on a larger table containing repeated values. The execution plan showed that the database sometimes preferred a full scan because reading the index and then visiting many rows cost more. I also noticed that an index increased the time needed for inserts. This experiment helped me understand that indexes are design choices rather than automatic performance fixes. In the next exercise I would compare composite indexes with separate single-column indexes and record the results more systematically.""",
    """The Floyd-Warshall algorithm computes shortest paths between every pair of vertices by gradually allowing more intermediate vertices. I implemented the matrix update with three nested loops and printed the matrix after each outer iteration. My first version produced incorrect values because I used zero for missing edges. Replacing those entries with infinity fixed the comparison. The main advantage is that the method is straightforward and also handles negative edges, provided the graph has no negative cycle. Its cubic running time makes it unsuitable for a very large sparse graph, where repeated single-source methods can be a better choice.""",
    """For the mini project, our group built a dashboard that summarizes match data. I worked on cleaning inconsistent team names and connecting the filtered data to the charts. One challenge was that a blank value was being converted into a string, so the filter treated it as a real category. I fixed this before aggregation. The final dashboard made the trends easier to discuss, but it still needs stronger validation and better handling of abandoned matches. I learned that attractive charts are not enough when the underlying data preparation is unclear.""",
]


def add_submission(db, assignment: Assignment, student: User, text: str, index: int) -> None:
    analysis = detector.analyze(text)
    previous = list(db.scalars(select(Submission.extracted_text).where(Submission.student_id == student.id).order_by(Submission.submitted_at.desc())).all())
    consistency, reasons = compare_style(text, previous)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    path = settings.upload_dir / f"seed_submission_{index}.txt"
    path.write_text(text, encoding="utf-8")
    item = Submission(
        assignment_id=assignment.id,
        student_id=student.id,
        original_filename=f"sample_assignment_{index}.txt",
        stored_path=str(path),
        extracted_text=text,
        word_count=word_count(text),
        ai_likelihood=analysis["ai_likelihood"],
        confidence=analysis["confidence"],
        method=analysis["method"],
        model_version=analysis["model_version"],
        style_consistency=consistency,
        style_reasons_json=json.dumps(reasons),
        citation_warnings_json=json.dumps(citation_warnings(text)),
        submitted_at=datetime.now(timezone.utc) - timedelta(days=(3 - index) * 8),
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


def seed() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(User.id).limit(1)) is not None:
            return
        teacher = User(name="Dr. Meera Shah", email="teacher@scriptsense.dev", password_hash=hash_password("Teacher@123"), role="teacher")
        student = User(name="Demo Student", email="student@scriptsense.dev", password_hash=hash_password("Student@123"), role="student")
        admin = User(name="Platform Admin", email="admin@scriptsense.dev", password_hash=hash_password("Admin@123"), role="admin")
        db.add_all([teacher, student, admin])
        db.flush()
        course = Course(name="Computer Science Project Lab", code="DEMO2026", teacher_id=teacher.id)
        db.add(course)
        db.flush()
        db.add(Enrollment(course_id=course.id, student_id=student.id))
        assignments = [
            Assignment(course_id=course.id, title="Database Performance Reflection", description="Explain what you observed while testing indexes.", due_at=datetime.now(timezone.utc) - timedelta(days=16)),
            Assignment(course_id=course.id, title="Algorithm Analysis Note", description="Describe an algorithm, an implementation issue, and a limitation.", due_at=datetime.now(timezone.utc) - timedelta(days=8)),
            Assignment(course_id=course.id, title="Mini Project Retrospective", description="Summarize your contribution, one challenge, and one learning.", due_at=datetime.now(timezone.utc) + timedelta(days=7)),
        ]
        db.add_all(assignments)
        db.flush()
        for index, (assignment, text) in enumerate(zip(assignments, SAMPLES, strict=True), 1):
            add_submission(db, assignment, student, text, index)
        db.commit()


if __name__ == "__main__":
    seed()
    print("Demo data created.")
    print("Teacher: teacher@scriptsense.dev / Teacher@123")
    print("Student: student@scriptsense.dev / Student@123")
    print("Admin: admin@scriptsense.dev / Admin@123")
