from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

class Answer(BaseModel):
    id: UUID
    answer_text: str
    is_correct: bool

class Question(BaseModel):
    id: UUID
    subject_id: UUID
    question_text: str
    question_type: str

    answers: List[Answer] = Field(default_factory=list)

class Subject(BaseModel):
    id: UUID
    name: str
    description: Optional[str] = None
