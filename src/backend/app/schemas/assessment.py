from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict

# Re-using Answer model from backend.app.models.assessment
# as it's a direct representation of an answer option
from src.backend.app.models.assessment import Answer 

class StudentAnswerPayload(BaseModel):
    user_id: UUID
    question_id: UUID
    answer_text: str # This can be extended to handle multiple choice answers more explicitly

class AssessmentQuestionResponse(BaseModel):
    id: UUID
    subject_id: UUID
    question_text: str
    question_type: str

    answers: List[Answer] = Field(default_factory=list) # Options for multiple choice

class AssessmentStartResponse(BaseModel):
    message: str
    first_question: Optional[AssessmentQuestionResponse] = None
    total_questions: int

class AssessmentSubmissionResponse(BaseModel):
    message: str
    is_correct: Optional[bool] = None # Will be determined by evaluation logic later
    next_question: Optional[AssessmentQuestionResponse] = None
    is_assessment_complete: bool
