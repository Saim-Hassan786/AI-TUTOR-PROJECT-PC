from typing import List
from uuid import UUID
from src.backend.app.db.supabase_client import get_supabase_client
from src.backend.app.models.assessment import Question, Answer
import asyncio

async def get_assessment_questions_by_subject_id(subject_id: UUID) -> List[Question]:
    """
    Fetches assessment questions for a given subject ID from Supabase, along with answers.
    """
    supabase = get_supabase_client()  # synchronous client by default

    # Fetch all questions for the subject
    response_questions = supabase.from_("questions").select("*").eq("subject_id", str(subject_id)).execute()


    questions_data = response_questions.data or []
    if not questions_data:
        return []

    # Fetch all answers for these questions in one query
    question_ids = [str(q["id"]) for q in questions_data]
    response_answers = supabase.from_("assessment_answers").select("*").in_("question_id", question_ids).execute()


    answers_data = response_answers.data or []

    # Group answers by question_id
    answers_map = {}
    for ans in answers_data:
        qid = ans["question_id"]
        if qid not in answers_map:
            answers_map[qid] = []
        answers_map[qid].append(Answer(
            id=UUID(ans["id"]),
            answer_text=ans["answer_text"],
            is_correct=ans["is_correct"]
        ))

    # Build final questions list
    questions = []
    for q in questions_data:
        questions.append(
            Question(
                id=UUID(q["id"]),
                subject_id=UUID(q["subject_id"]),
                question_text=q["question_text"],
                question_type=q["question_type"],
                                answers=answers_map.get(str(q["id"]), [])
            )
        )

    return questions
