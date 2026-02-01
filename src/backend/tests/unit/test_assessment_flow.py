import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI, status
from uuid import UUID, uuid4
from unittest.mock import MagicMock, AsyncMock
from src.backend.app.api.assessment_flow import router
from src.backend.app.services.assessment_service import AssessmentService
from src.backend.app.models.assessment import Question, Answer
from src.backend.app.db.supabase_client import get_supabase_client
from supabase import Client
import warnings

# Ignore DeprecationWarnings from Supabase client
warnings.filterwarnings("ignore", category=DeprecationWarning)

@pytest.fixture
def test_app():
    app = FastAPI()
    app.include_router(router, prefix="/api/v1/assessment/flow")
    return app

@pytest.fixture
def python_subject_id():
    return UUID("77a2919c-7b21-4e6e-85f6-0412f7c0d310")

@pytest.fixture
def mock_questions_list(python_subject_id):
    return [
        Question(
            id=uuid4(),
            subject_id=python_subject_id,
            question_text="Q1: What is 2+2?",
            question_type="multiple_choice",
            answers=[Answer(id=uuid4(), answer_text="4", is_correct=True)]
        ),
        Question(
            id=uuid4(),
            subject_id=python_subject_id,
            question_text="Q2: What is the capital of France?",
            question_type="multiple_choice",
            answers=[Answer(id=uuid4(), answer_text="Paris", is_correct=True)]
        ),
        Question(
            id=uuid4(),
            subject_id=python_subject_id,
            question_text="Q3: What is the largest ocean?",
            question_type="multiple_choice",
            answers=[Answer(id=uuid4(), answer_text="Pacific", is_correct=True)]
        ),
    ]

@pytest.mark.asyncio
async def test_get_next_question_success(
    test_app, mocker, python_subject_id, mock_questions_list
):
    user_id = uuid4()
    answered_question_ids = {mock_questions_list[0].id} # User answered Q1

    mocker.patch(
        "src.backend.app.api.assessment_flow.get_supabase_client",
        return_value=MagicMock(spec=Client)
    )

    mock_service_instance = MagicMock(spec=AssessmentService)
    mocker.patch(
        "src.backend.app.api.assessment_flow.AssessmentService",
        return_value=mock_service_instance
    )

    mock_service_instance.get_all_questions_for_subject.return_value = mock_questions_list
    mock_service_instance.get_answered_questions_for_user_and_subject.return_value = answered_question_ids

    payload = {
        "user_id": str(user_id),
        "subject_id": str(python_subject_id)
    }

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        response = await client.post("/api/v1/assessment/flow/next_question", json=payload)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["message"] == "Next question retrieved successfully."
    assert data["is_assessment_complete"] is False
    assert data["next_question"]["id"] == str(mock_questions_list[1].id) # Expect Q2
    mock_service_instance.get_all_questions_for_subject.assert_called_once_with(python_subject_id)
    mock_service_instance.get_answered_questions_for_user_and_subject.assert_called_once_with(user_id, python_subject_id)

@pytest.mark.asyncio
async def test_get_next_question_assessment_complete(
    test_app, mocker, python_subject_id, mock_questions_list
):
    user_id = uuid4()
    # User answered all questions
    answered_question_ids = {q.id for q in mock_questions_list}

    mocker.patch(
        "src.backend.app.api.assessment_flow.get_supabase_client",
        return_value=MagicMock(spec=Client)
    )

    mock_service_instance = MagicMock(spec=AssessmentService)
    mocker.patch(
        "src.backend.app.api.assessment_flow.AssessmentService",
        return_value=mock_service_instance
    )

    mock_service_instance.get_all_questions_for_subject.return_value = mock_questions_list
    mock_service_instance.get_answered_questions_for_user_and_subject.return_value = answered_question_ids

    payload = {
        "user_id": str(user_id),
        "subject_id": str(python_subject_id)
    }

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        response = await client.post("/api/v1/assessment/flow/next_question", json=payload)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["message"] == "Assessment complete! All questions answered."
    assert data["is_assessment_complete"] is True
    assert data["next_question"] is None
    mock_service_instance.get_all_questions_for_subject.assert_called_once_with(python_subject_id)
    mock_service_instance.get_answered_questions_for_user_and_subject.assert_called_once_with(user_id, python_subject_id)

@pytest.mark.asyncio
async def test_get_next_question_no_questions_for_subject(
    test_app, mocker, python_subject_id
):
    user_id = uuid4()

    mocker.patch(
        "src.backend.app.api.assessment_flow.get_supabase_client",
        return_value=MagicMock(spec=Client)
    )

    mock_service_instance = MagicMock(spec=AssessmentService)
    mocker.patch(
        "src.backend.app.api.assessment_flow.AssessmentService",
        return_value=mock_service_instance
    )

    mock_service_instance.get_all_questions_for_subject.return_value = [] # No questions
    mock_service_instance.get_answered_questions_for_user_and_subject.return_value = set()

    payload = {
        "user_id": str(user_id),
        "subject_id": str(python_subject_id)
    }

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        response = await client.post("/api/v1/assessment/flow/next_question", json=payload)

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "No questions found for this subject." in response.json()["detail"]
    mock_service_instance.get_all_questions_for_subject.assert_called_once_with(python_subject_id)
    mock_service_instance.get_answered_questions_for_user_and_subject.assert_not_called() # Should not be called if no questions
