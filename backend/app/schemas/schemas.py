from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# User Schemas
class UserBase(BaseModel):
    name: str
    email: EmailStr
    role: str = "student"

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True

# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

# Sentence Analysis Schema (Legacy)
class SentenceAnalysis(BaseModel):
    sentence: str
    ai_probability: float
    human_probability: float
    risk_level: str
    reasons: List[str]

# Model breakdown
class ModelScores(BaseModel):
    transformer_score: float
    gpt2_perplexity_score: float
    statistical_score: float
    writing_deviation_score: Optional[float] = None

# Submission Schemas
class SubmissionResult(BaseModel):
    submission_id: str
    file_name: str
    ai_probability: float
    human_probability: float
    confidence_level: str
    reliability_score: int
    explanations: List[str]
    prompt_leakage_flags: List[str]
    sentence_analysis: List[SentenceAnalysis]
    model_scores: ModelScores
    mixed_label: str = "Unknown"
    heatmap_data: Optional[List[Dict[str, Any]]] = None
    
    # NEW FIELDS for Calibrated Pipeline
    tier: Optional[int] = None
    fallback: Optional[str] = None
    document_score: Optional[float] = None
    peak_score: Optional[float] = None
    localized_flag: Optional[bool] = None
    xai: Optional[Dict[str, Any]] = None

class SubmissionHistoryResponse(BaseModel):
    id: str
    file_name: str
    ai_probability: float
    human_probability: float
    confidence_level: str
    created_at: datetime

    class Config:
        from_attributes = True

# Writing Profile Schemas
class WritingProfileSample(BaseModel):
    text: str
    added_at: datetime = Field(default_factory=datetime.utcnow)

class WritingProfileResponse(BaseModel):
    id: str
    user_id: str
    sample_count: int
    avg_sentence_length: float
    vocabulary_richness: float
    style_metrics: Dict[str, Any]
    updated_at: datetime

# Teacher Analytics Schemas
class TeacherDashboardStats(BaseModel):
    total_submissions: int
    average_ai_probability: float
    high_risk_submissions_count: int
    insights: List[Dict[str, Any]] = []

class StudentSubmissionSummary(BaseModel):
    id: str
    student_name: str
    student_email: str
    file_name: str
    ai_probability: float
    confidence_level: str
    created_at: datetime

class StudentDetailsResponse(BaseModel):
    id: str
    name: str
    email: str
    total_submissions: int
    average_ai_probability: float
    submissions: List[SubmissionHistoryResponse]
    writing_profile: Optional[WritingProfileResponse] = None

# Admin Analytics Schemas
class AdminDashboardStats(BaseModel):
    total_users: int
    total_submissions: int
    active_students_count: int
    active_teachers_count: int
    average_ai_score_platform: float
    system_status: Dict[str, Any]
