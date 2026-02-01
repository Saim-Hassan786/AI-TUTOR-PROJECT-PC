from typing import List, Optional
from uuid import UUID
from src.backend.app.db.assessment_supabase_client import get_assessment_questions_by_subject_id
from src.backend.app.models.assessment import Question
from src.backend.app.schemas.assessment import StudentAnswerPayload
from supabase import Client

class AssessmentService:
    def __init__(self, supabase_client: Client):
        self.supabase_client = supabase_client
        # For simplicity, we might load all questions for a subject once
        # In a real application, this would be managed more robustly
        # For now, we'll fetch them on demand.

    async def get_all_questions_for_subject(self, subject_id: UUID) -> List[Question]:
        """
        Retrieves all questions for a given subject.
        """
        return await get_assessment_questions_by_subject_id(subject_id)

    async def save_student_answer(self, student_answer: StudentAnswerPayload) -> dict:
        """
        Saves a student's answer to the database.
        """
        try:
            # Assuming a table named 'student_answers'
            response = self.supabase_client.from_('assessment_answers').insert(
                {
                    "student_id": str(student_answer.user_id),
                    "question_id": str(student_answer.question_id),
                    "answer": student_answer.answer_text,
                    # Add other fields like 'is_correct', 'submission_time' later
                }
            ).execute()
            return {"success": True, "data": response.data}
        except Exception as e:
            # Log the exception for debugging
            print(f"Error saving student answer: {e}")
            return {"success": False, "error": str(e)}

    async def get_answered_questions_for_user_and_subject(self, user_id: UUID, subject_id: UUID) -> set[UUID]:
        """
        Retrieves a set of question IDs that a specific user has already answered for a given subject.
        """
        try:
            response = self.supabase_client.from_('assessment_answers').select('question_id').eq('student_id', str(user_id)).execute()
            answered_question_ids = {UUID(record['question_id']) for record in response.data}
            return answered_question_ids
        except Exception as e:
            print(f"Error retrieving answered questions: {e}")
            return set()

    # Later, we can add methods for:
    # - get_next_question(current_question_id, subject_id, user_id)
    # - evaluate_answer(question_id, submitted_answer)
