import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4
from src.backend.app.services.assessment_service import AssessmentService
from src.backend.app.models.assessment import Question, Answer
from src.backend.app.schemas.assessment import StudentAnswerPayload
from supabase import Client
import warnings

# Ignore DeprecationWarnings from Supabase client
warnings.filterwarnings("ignore", category=DeprecationWarning)

@pytest.fixture
def mock_supabase_client_for_service():
    """Mocks the Supabase client for the service layer."""
    mock_client = MagicMock(spec=Client)
    mock_from = MagicMock()
    mock_insert = MagicMock()
    mock_execute = MagicMock(return_value=MagicMock(data=[{"id": str(uuid4())}], count=1))
    mock_from.insert.return_value = mock_insert
    mock_insert.execute.return_value = mock_execute
    mock_client.from_.return_value = mock_from
    return mock_client

@pytest.fixture
def assessment_service(mock_supabase_client_for_service):
    """Provides an instance of AssessmentService with a mocked Supabase client."""
    return AssessmentService(mock_supabase_client_for_service)

@pytest.fixture
def mock_get_assessment_questions_by_subject_id(mocker):
    """Mocks the function that fetches questions from Supabase."""
    return mocker.patch(
        'src.backend.app.services.assessment_service.get_assessment_questions_by_subject_id',
        new_callable=AsyncMock
    )

@pytest.mark.asyncio
async def test_get_all_questions_for_subject(assessment_service, mock_get_assessment_questions_by_subject_id):
    subject_id = uuid4()
    mock_questions = [
        Question(
            id=uuid4(),
            subject_id=subject_id,
            question_text="What is Python?",
            question_type="multiple_choice",
            difficulty="easy",
            answers=[Answer(id=uuid4(), answer_text="A snake", is_correct=False)]
        )
    ]
    mock_get_assessment_questions_by_subject_id.return_value = mock_questions
    questions = await assessment_service.get_all_questions_for_subject(subject_id)
    mock_get_assessment_questions_by_subject_id.assert_called_once_with(subject_id)
    assert len(questions) == 1
    assert questions[0].question_text == "What is Python?"

@pytest.mark.asyncio
async def test_save_student_answer(assessment_service, mock_supabase_client_for_service):
    user_id = uuid4()
    question_id = uuid4()
    answer_payload = StudentAnswerPayload(
        user_id=user_id,
        question_id=question_id,
        answer_text="My answer"
    )

    result = await assessment_service.save_student_answer(answer_payload)

    mock_supabase_client_for_service.from_.assert_called_once_with('assessment_answers')
    mock_supabase_client_for_service.from_().insert.assert_called_once_with(
        {
            "student_id": str(user_id),
            "question_id": str(question_id),
            "answer": "My answer",
        }
    )
    mock_supabase_client_for_service.from_().insert().execute.assert_called_once()
    assert result["success"] is True

@pytest.mark.asyncio
async def test_save_student_answer_failure(assessment_service, mock_supabase_client_for_service):
    user_id = uuid4()
    question_id = uuid4()
    answer_payload = StudentAnswerPayload(
        user_id=user_id,
        question_id=question_id,
        answer_text="My answer"
    )
    mock_supabase_client_for_service.from_().insert().execute.side_effect = Exception("DB Error")
    result = await assessment_service.save_student_answer(answer_payload)
    assert result["success"] is False
    assert "DB Error" in result["error"]
