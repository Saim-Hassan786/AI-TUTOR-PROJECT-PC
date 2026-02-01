import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI, status
from uuid import UUID, uuid4
from unittest.mock import MagicMock, AsyncMock
from src.backend.app.api.assessment import router
from src.backend.app.services.assessment_service import AssessmentService
from src.backend.app.models.assessment import Question, Answer
from src.backend.app.schemas.assessment import StudentAnswerPayload
import warnings

# Ignore DeprecationWarnings from Supabase client
warnings.filterwarnings("ignore", category=DeprecationWarning)

@pytest.fixture
def test_app():
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    return app

@pytest.fixture
def python_subject_id():
    return UUID("77a2919c-7b21-4e6e-85f6-0412f7c0d310")

@pytest.fixture
def mock_question(python_subject_id):
    return Question(
        id=uuid4(),
        subject_id=python_subject_id,
        question_text="What is the capital of France?",
        question_type="multiple_choice",
        answers=[
            Answer(id=uuid4(), answer_text="Paris", is_correct=True),
            Answer(id=uuid4(), answer_text="London", is_correct=False),
        ]
    )

@pytest.mark.asyncio
async def test_start_assessment_success(test_app, mocker, python_subject_id, mock_question):
    # Patch the service exactly where the router imports it
    mock_service_class = mocker.patch('src.backend.app.api.assessment.AssessmentService')
    mock_service_instance = MagicMock(spec=AssessmentService)
    mock_service_class.return_value = mock_service_instance
    mock_service_instance.get_all_questions_for_subject.return_value = [mock_question]

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        response = await client.get(f"/api/v1/assessment/{python_subject_id}/start")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["message"] == f"Assessment started for subject {python_subject_id}"
    assert data["total_questions"] == 1
    assert data["first_question"]["id"] == str(mock_question.id)
    assert data["first_question"]["question_text"] == mock_question.question_text
    mock_service_instance.get_all_questions_for_subject.assert_called_once_with(python_subject_id)

@pytest.mark.asyncio
async def test_start_assessment_no_questions_found(test_app, mocker, python_subject_id):
    mock_service_class = mocker.patch('src.backend.app.api.assessment.AssessmentService')
    mock_service_instance = MagicMock(spec=AssessmentService)
    mock_service_class.return_value = mock_service_instance
    mock_service_instance.get_all_questions_for_subject.return_value = []

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        response = await client.get(f"/api/v1/assessment/{python_subject_id}/start")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "No questions found" in response.json()["detail"]
    mock_service_instance.get_all_questions_for_subject.assert_called_once_with(python_subject_id)

@pytest.mark.asyncio
async def test_submit_answer_success(test_app, mocker, mock_question):
    user_id = uuid4()
    payload = {
        "user_id": str(user_id),             # Convert UUID to string for JSON
        "question_id": str(mock_question.id),
        "answer_text": "Paris"
    }

    mock_service_class = mocker.patch('src.backend.app.api.assessment.AssessmentService')
    mock_service_instance = MagicMock(spec=AssessmentService)
    mock_service_class.return_value = mock_service_instance
    mock_service_instance.save_student_answer = AsyncMock(return_value={"success": True, "data": {}})

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        response = await client.post(f"/api/v1/assessment/{mock_question.id}/answer", json=payload)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["message"] == "Answer submitted successfully."
    assert data["is_assessment_complete"] is False
    mock_service_instance.save_student_answer.assert_called_once()

@pytest.mark.asyncio
async def test_submit_answer_mismatched_question_id(test_app, mocker):
    user_id = uuid4()
    correct_question_id = uuid4()
    wrong_question_id = uuid4()
    payload = {
        "user_id": str(user_id),
        "question_id": str(wrong_question_id),  # Mismatched
        "answer_text": "Some Answer"
    }

    mock_service_class = mocker.patch('src.backend.app.api.assessment.AssessmentService')
    mock_service_instance = MagicMock(spec=AssessmentService)
    mock_service_class.return_value = mock_service_instance
    mock_service_instance.save_student_answer = AsyncMock()  # Not expected to be called

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        response = await client.post(f"/api/v1/assessment/{correct_question_id}/answer", json=payload)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Question ID in path and payload do not match." in response.json()["detail"]
    mock_service_instance.save_student_answer.assert_not_called()

@pytest.mark.asyncio
async def test_submit_answer_service_failure(test_app, mocker, mock_question):
    user_id = uuid4()
    payload = {
        "user_id": str(user_id),
        "question_id": str(mock_question.id),
        "answer_text": "Paris"
    }

    mock_service_class = mocker.patch('src.backend.app.api.assessment.AssessmentService')
    mock_service_instance = MagicMock(spec=AssessmentService)
    mock_service_class.return_value = mock_service_instance
    mock_service_instance.save_student_answer = AsyncMock(return_value={"success": False, "error": "DB write error"})

    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as client:
        response = await client.post(f"/api/v1/assessment/{mock_question.id}/answer", json=payload)

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert "Failed to save answer: DB write error" in response.json()["detail"]
    mock_service_instance.save_student_answer.assert_called_once()
