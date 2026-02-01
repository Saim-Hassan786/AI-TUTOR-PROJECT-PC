from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from uuid import UUID
from src.backend.app.schemas.assessment import (
    AssessmentStartResponse,
    AssessmentQuestionResponse,
    StudentAnswerPayload,
    AssessmentSubmissionResponse
)
from src.backend.app.services.assessment_service import AssessmentService
from src.backend.app.db.supabase_client import get_supabase_client
from supabase import Client

router = APIRouter()

def get_assessment_service(supabase_client: Client = Depends(get_supabase_client)) -> AssessmentService:
    return AssessmentService(supabase_client)

@router.get("/assessment/{subject_id}/start", response_model=AssessmentStartResponse)
async def start_assessment(
    subject_id: UUID,
    assessment_service: AssessmentService = Depends(get_assessment_service)
):
    """
    Initiates an assessment for a given subject and returns the first question.
    """
    questions = await assessment_service.get_all_questions_for_subject(subject_id)
    
    if not questions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No questions found for subject ID: {subject_id}"
        )
    
    first_question = questions[0]
    
    # Convert Question model to AssessmentQuestionResponse schema
    first_question_response = AssessmentQuestionResponse(
        id=first_question.id,
        subject_id=first_question.subject_id,
        question_text=first_question.question_text,
        question_type=first_question.question_type,

        answers=first_question.answers # This assumes answers are already Question objects with Answer sub-objects
    )

    return AssessmentStartResponse(
        message=f"Assessment started for subject {subject_id}",
        first_question=first_question_response,
        total_questions=len(questions)
    )

@router.post("/assessment/{question_id}/answer", response_model=AssessmentSubmissionResponse)
async def submit_answer(
    question_id: UUID,
    payload: StudentAnswerPayload,
    assessment_service: AssessmentService = Depends(get_assessment_service)
):
    """
    Submits a student's answer for a specific question.
    """
    if payload.question_id != question_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question ID in path and payload do not match."
        )

    save_result = await assessment_service.save_student_answer(payload)
    
    if not save_result["success"]:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save answer: {save_result['error']}"
        )
    
    # For now, just confirm submission. No evaluation or next question logic yet.
    return AssessmentSubmissionResponse(
        message="Answer submitted successfully.",
        is_assessment_complete=False # Placeholder
    )
