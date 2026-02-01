from fastapi import APIRouter, Depends, HTTPException, status
from uuid import UUID
from supabase import Client
from pydantic import BaseModel

from src.backend.app.services.assessment_service import AssessmentService
from src.backend.app.db.supabase_client import get_supabase_client
from src.backend.app.schemas.assessment import AssessmentSubmissionResponse, AssessmentQuestionResponse, AssessmentStartResponse, StudentAnswerPayload, Answer
from src.backend.app.models.assessment import Question

router = APIRouter()

class NextQuestionRequest(BaseModel):
    user_id: UUID
    subject_id: UUID

@router.post("/next_question", response_model=AssessmentSubmissionResponse)
async def get_next_question_api(
    request: NextQuestionRequest,
    supabase_client: Client = Depends(get_supabase_client)
):
    service = AssessmentService(supabase_client)

    # 1. Get all questions for the subject
    all_questions = await service.get_all_questions_for_subject(request.subject_id)
    if not all_questions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No questions found for this subject."
        )

    # 2. Get answered questions for the user and subject
    answered_question_ids = await service.get_answered_questions_for_user_and_subject(
        request.user_id, request.subject_id
    )

    next_question = None
    is_assessment_complete = False

    # 3. Find the first unanswered question
    for question in all_questions:
        if question.id not in answered_question_ids:
            next_question = AssessmentQuestionResponse(**question.model_dump())
            break

    if next_question is None:
        is_assessment_complete = True
        message = "Assessment complete! All questions answered."
    else:
        message = "Next question retrieved successfully."

    return AssessmentSubmissionResponse(
        message=message,
        next_question=next_question,
        is_assessment_complete=is_assessment_complete
    )
