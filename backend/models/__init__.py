"""Pydantic models for SABIA API"""

from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import uuid


class UserRole:
    ADMIN = "admin"
    VALIDATOR = "validator"


class UserCreate(BaseModel):
    email: str
    password: str
    name: str
    role: str = UserRole.VALIDATOR


class UserLogin(BaseModel):
    email: str
    password: str


class UserModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    role: str = UserRole.VALIDATOR
    hashed_password: str
    is_active: bool = True
    assigned_petitions: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    is_active: bool
    assigned_petitions_count: int = 0
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ConfigModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    cost_per_million_input: float = 0.075
    cost_per_million_output: float = 0.30
    similarity_threshold: float = 0.85
    max_iterations: int = 5
    sample_size_per_iteration: int = 15
    quality_threshold: float = 4.0
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ConfigUpdate(BaseModel):
    cost_per_million_input: Optional[float] = None
    cost_per_million_output: Optional[float] = None
    similarity_threshold: Optional[float] = None
    max_iterations: Optional[int] = None
    sample_size_per_iteration: Optional[int] = None
    quality_threshold: Optional[float] = None


class PetitionModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    question: str
    question_hash: str
    cluster_id: Optional[int] = None
    response: Optional[str] = None
    ai_score: Optional[float] = None
    human_score: Optional[float] = None
    iteration_generated: Optional[int] = None
    is_approved: bool = False
    is_cached: bool = False
    tokens_input: int = 0
    tokens_output: int = 0
    cost: float = 0.0
    assigned_to: Optional[str] = None
    validated_by: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class IterationModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    iteration_number: int
    status: str = "pending"
    total_questions: int = 0
    processed_questions: int = 0
    avg_quality: float = 0.0
    total_cost: float = 0.0
    total_tokens_input: int = 0
    total_tokens_output: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DocumentModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    doc_type: str
    content: str
    chunks_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProcessStateModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = "main_state"
    current_iteration: int = 0
    total_petitions: int = 0
    processed_petitions: int = 0
    unique_petitions: int = 0
    cached_responses: int = 0
    total_cost_estimated: float = 0.0
    total_cost_real: float = 0.0
    input_file_hash: Optional[str] = None
    status: str = "idle"
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class FeedbackItem(BaseModel):
    petition_id: str
    score: float


class FeedbackBatch(BaseModel):
    iteration_id: str
    feedbacks: List[FeedbackItem]


class StatsResponse(BaseModel):
    total_petitions: int
    unique_petitions: int
    processed_petitions: int
    cached_responses: int
    current_iteration: int
    avg_quality: float
    total_cost_estimated: float
    total_cost_real: float
    status: str
    iterations: List[Dict[str, Any]]
    quality_by_iteration: List[Dict[str, Any]]
    cost_by_iteration: List[Dict[str, Any]]


class TestRAGRequest(BaseModel):
    question: str
