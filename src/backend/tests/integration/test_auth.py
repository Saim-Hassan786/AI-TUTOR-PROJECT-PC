import pytest
from fastapi import status
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch, PropertyMock
from datetime import datetime

from src.backend.app.main import app
from src.backend.app.db.supabase_client import get_supabase_client, get_supabase_admin_client
from src.backend.app.services.auth_service import AuthService
from src.backend.app.api.auth import get_auth_service # Import the dependency provider

# --- Fixtures ---
@pytest.fixture(name="supabase_mock")
def supabase_mock_fixture():
    mock_client = MagicMock()
    mock_client.auth = MagicMock()
    # Provide default return_value for chained methods to avoid AttributeError
    mock_client.from_.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data = {}
    mock_client.from_.return_value.insert.return_value.execute.return_value.data = []
    mock_client.from_.return_value.update.return_value.eq.return_value.execute.return_value.data = []
    return mock_client

@pytest.fixture(name="supabase_admin_mock")
def supabase_admin_mock_fixture():
    mock_client = MagicMock()
    mock_client.from_ = MagicMock()
    mock_client.auth = MagicMock()
    # Provide default return_value for chained methods to avoid AttributeError
    mock_client.from_.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data = {} # Default for select single
    mock_client.from_.return_value.insert.return_value.execute.return_value.data = [] # Default for insert
    mock_client.from_.return_value.update.return_value.eq.return_value.execute.return_value.data = [] # Default for update
    return mock_client

@pytest.fixture(autouse=True)
def override_dependencies(supabase_mock: MagicMock, supabase_admin_mock: MagicMock, mocker):
    # Patch settings to avoid validation errors during test collection
    mocker.patch("src.backend.app.core.config.settings.JWT_SECRET", "super-secret-test-key")
    mocker.patch("src.backend.app.core.config.settings.ALGORITHM", "HS256")
    mocker.patch("src.backend.app.core.config.settings.SUPABASE_URL", "http://localhost:8000")
    mocker.patch("src.backend.app.core.config.settings.SUPABASE_ANON_KEY", "anon_key")
    mocker.patch("src.backend.app.core.config.settings.SUPABASE_SERVICE_ROLE_KEY", "service_role_key")


    app.dependency_overrides[get_auth_service] = lambda: AuthService(supabase_mock, supabase_admin_mock)
    yield
    app.dependency_overrides.clear()

@pytest.fixture(name="client")
def client_fixture():
    return TestClient(app)

# --- Test Data ---
TEST_USERNAME = "testuser"
TEST_EMAIL = "test@example.com"
TEST_PASSWORD = "Password123!" # Meets policy: min 8, digit, symbol, upper, lower
TEST_INVALID_PASSWORD = "short"
TEST_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJzb21lLXN1c2VyLWlkIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
TEST_USER_ID = "uuid-123"

# --- Test Cases ---

def test_register_user_success(client: TestClient, supabase_mock: MagicMock, supabase_admin_mock: MagicMock):
    # Mock sign_up response - CRITICAL: Mock object must directly have 'user' and 'session' attributes
    mock_user = MagicMock(id=TEST_USER_ID, email=TEST_EMAIL, email_confirmed_at=datetime.utcnow())
    mock_auth_response = MagicMock()
    mock_auth_response.user = mock_user
    mock_auth_response.session = None # Sign-up doesn't typically return a session
    supabase_mock.auth.sign_up.return_value = mock_auth_response

    # Mock admin client for profile check (no existing profile) and insert
    # Ensure sequential return_value for from_ calls if multiple are made in the service.
    # AuthService calls from_("profiles") to select, then from_("profiles") to insert.
    mock_select_execute_return = MagicMock(data=[])
    mock_insert_execute_return = MagicMock(data=[
        {"id": TEST_USER_ID, "username": TEST_USERNAME, "email": TEST_EMAIL, "is_verified": False, "created_at": datetime.utcnow().isoformat()}
    ])
    
    # Configure side_effect for supabase_admin_mock.from_.return_value.execute
    # This should be on the 'execute' call, not on from_ directly
    mock_from_profiles = MagicMock()
    mock_from_profiles.select.return_value.eq.return_value.execute.return_value = mock_select_execute_return
    mock_from_profiles.insert.return_value.execute.return_value = mock_insert_execute_return

    # Use a side_effect on the "from_" call to handle the sequential calls
    supabase_admin_mock.from_.side_effect = [
        mock_from_profiles, # For the select call
        mock_from_profiles  # For the insert call (from_("profiles") is called again)
    ]

    response = client.post(
        "/api/v1/auth/register",
        json={"username": TEST_USERNAME, "email": TEST_EMAIL, "password": TEST_PASSWORD}
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["message"] == "User registered successfully. Please check your email for verification."
    assert response.json()["user_id"] == TEST_USER_ID
    supabase_mock.auth.sign_up.assert_called_once_with(
        {"email": TEST_EMAIL, "password": TEST_PASSWORD, "options": {"data": {"username": TEST_USERNAME}}}
    )
    supabase_admin_mock.from_.assert_any_call("profiles")
    mock_from_profiles.insert.assert_called_once() # Verify insert was called on the mock for profiles


def test_register_user_duplicate_email(client: TestClient, supabase_mock: MagicMock):
    # Simulate a Supabase AuthApiError
    class MockAuthApiError(Exception):
        def __init__(self, message, status_code=400):
            super().__init__(message)
            self.message = message
            self.status_code = status_code
        def __str__(self):
            # This string must exactly match what AuthService checks for
            return f"AuthApiError: duplicate key value violates unique constraint - {self.message}"

    mock_exception = MockAuthApiError("Email already exists")
    supabase_mock.auth.sign_up.side_effect = mock_exception

    response = client.post(
        "/api/v1/auth/register",
        json={"username": TEST_USERNAME, "email": TEST_EMAIL, "password": TEST_PASSWORD}
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json()["detail"] == "Account with this email already exists."
    supabase_mock.auth.sign_up.assert_called_once()


def test_register_user_invalid_password(client: TestClient):
    response = client.post(
        "/api/v1/auth/register",
        json={"username": TEST_USERNAME, "email": TEST_EMAIL, "password": TEST_INVALID_PASSWORD}
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    detail_messages = [error["msg"] for error in response.json()["detail"]]
    assert "String should have at least 8 characters" in detail_messages


def test_login_user_success(client: TestClient, supabase_mock: MagicMock, supabase_admin_mock: MagicMock, mocker):
    # Mock sign_in_with_password response
    mock_user = MagicMock(id=TEST_USER_ID, email_confirmed_at=datetime.utcnow())
    mock_session = MagicMock(access_token="mock-access-token", refresh_token="mock-refresh-token")

    mock_auth_response = MagicMock(user=mock_user, session=mock_session)
    supabase_mock.auth.sign_in_with_password.return_value = mock_auth_response

    # Mock profile response (initial unverified)
    mock_profile_select_execute_return = MagicMock(data={"is_verified": False})
    # Mock the update call's execute method to return data
    mock_profile_update_execute_return = MagicMock(data=[{"is_verified": True}])
    
    # Configure side_effect for from_ to handle sequential select then update
    mock_from_profiles_for_select = MagicMock()
    mock_from_profiles_for_select.select.return_value.eq.return_value.single.return_value.execute.return_value = mock_profile_select_execute_return

    mock_from_profiles_for_update = MagicMock()
    mock_from_profiles_for_update.update.return_value.eq.return_value.execute.return_value = mock_profile_update_execute_return

    supabase_admin_mock.from_.side_effect = [
        mock_from_profiles_for_select,
        mock_from_profiles_for_update
    ]

    # Patch JWT creation
    mocker.patch("src.backend.app.services.auth_service.create_access_token", return_value="mock-jwt-token")

    response = client.post(
        "/api/v1/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["access_token"] == "mock-jwt-token"
    assert response.json()["token_type"] == "bearer"
    supabase_mock.auth.sign_in_with_password.assert_called_once_with(
        {"email": TEST_EMAIL, "password": TEST_PASSWORD}
    )
    mock_from_profiles_for_select.select.assert_called_once()
    mock_from_profiles_for_update.update.assert_called_once_with({"is_verified": True})


def test_login_user_invalid_credentials(client: TestClient, supabase_mock: MagicMock):
    # Simulate Supabase's behavior for invalid credentials by raising an exception
    mock_exception_message = "Invalid login credentials"
    supabase_mock.auth.sign_in_with_password.side_effect = Exception(mock_exception_message)

    response = client.post(
        "/api/v1/auth/login",
        json={"email": TEST_EMAIL, "password": "wrongpassword"}
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"] == f"Login failed: {mock_exception_message}"
    supabase_mock.auth.sign_in_with_password.assert_called_once()


def test_forgot_password_success(client: TestClient, supabase_mock: MagicMock):
    # Mock reset_password_email to indicate success (often returns None)
    supabase_mock.auth.reset_password_email.return_value = None

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": TEST_EMAIL}
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["message"] == "Password reset email sent successfully. Check your inbox."
    supabase_mock.auth.reset_password_email.assert_called_once_with(TEST_EMAIL)


def test_reset_password_success(client: TestClient, mocker, supabase_admin_mock: MagicMock):
    # Mock JWT decode - patch where it's used in auth_service
    mock_decode = mocker.patch("jose.jwt.decode")
    mock_decode.return_value = {"sub": TEST_USER_ID}

    # Mock update_user response
    # Mock update_user response to simulate supabase.client.Auth.UserResponse object
    mock_user = MagicMock(id=TEST_USER_ID, email=TEST_EMAIL) # Simulate a user object
    mock_data = MagicMock(user=mock_user) # Simulate a data object with a user attribute
    mock_user_response = MagicMock(data=mock_data, error=None) # Simulate the full UserResponse object
    supabase_admin_mock.auth.update_user.return_value = mock_user_response
    response = client.post(
        "/api/v1/auth/reset-password",
        json={"token": TEST_TOKEN, "new_password": TEST_PASSWORD}
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["message"] == "Password updated successfully."
    # Verify the JWT decode was called with the token
    mock_decode.assert_called_once()
    # Verify update_user was called correctly
    supabase_admin_mock.auth.update_user.assert_called_once_with({"password": TEST_PASSWORD}, user_id=TEST_USER_ID)

def test_reset_password_invalid_new_password(client: TestClient):
    response = client.post(
        "/api/v1/auth/reset-password",
        json={"token": TEST_TOKEN, "new_password": TEST_INVALID_PASSWORD}
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    detail_messages = [error["msg"] for error in response.json()["detail"]]
    assert "String should have at least 8 characters" in detail_messages
