from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


class UserRole(str, Enum):
    TEACHER = "teacher"
    STUDENT = "student"


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole


class UserCreate(UserBase):
    password: str
    class_name: Optional[str] = None  # Required for students


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class User(UserBase):
    id: str
    class_name: Optional[str] = None  # For students
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: User


class ExamCreate(BaseModel):
    subject: str
    topic: str
    class_name: str
    num_questions: int
    questions: List[str]  # List of question texts


class Exam(BaseModel):
    id: str
    subject: str
    topic: str
    class_name: str
    num_questions: int
    questions: List[str]  # List of question texts
    teacher_id: str
    reference_material: str  # Text extracted from uploaded PDF
    pdf_file_id: Optional[str] = None  # GridFS file ID for the PDF
    processing_job_id: Optional[str] = None  # Processing job ID
    processing_status: Optional[str] = "pending"  # pending, processing, completed, failed
    questions_and_contexts: Optional[List[Dict[str, str]]] = None  # [{question, context}]
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True


class QuestionCorrection(BaseModel):
    question_number: int
    question: Optional[str] = None  # The actual question text
    student_answer: str
    model_answer: str
    marks_obtained: int
    max_marks: int
    feedback: str


class SubmissionCreate(BaseModel):
    exam_id: str
    student_id: str


class Submission(SubmissionCreate):
    id: str
    ocr_text: str
    score: int
    total_marks: int
    grade: str
    feedback: str
    corrections: List[QuestionCorrection]
    processed_at: datetime = Field(default_factory=datetime.utcnow)
    file_id: Optional[str] = None  # GridFS file ID

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    exam_id: str
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[str] = []
