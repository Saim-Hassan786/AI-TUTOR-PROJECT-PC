from fastapi import APIRouter, Depends, status
from src.backend.app.schemas.auth import (
    UserCreate,
    UserLogin,
    PasswordResetRequest,
    PasswordReset,
    Token,
    UserRegistrationResponse,
    MessageResponse,
)
from src.backend.app.services.auth_service import AuthService
from src.backend.app.db.supabase_client import get_supabase_client, get_supabase_admin_client

router = APIRouter(prefix="/auth", tags=["auth"])

# Dependency function to provide an AuthService instance
def get_auth_service() -> AuthService:
    supabase = get_supabase_client()
    supabase_admin = get_supabase_admin_client()
    return AuthService(supabase, supabase_admin)


@router.post(
    "/register",
    response_model=UserRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    user_data: UserCreate,
    auth_service: AuthService = Depends(get_auth_service)
) -> UserRegistrationResponse:
    """
    Register a new user.
    """
    response_data = await auth_service.register_user(user_data)
    return UserRegistrationResponse(**response_data)


@router.post(
    "/login",
    response_model=Token
)
async def login(
    user_data: UserLogin,
    auth_service: AuthService = Depends(get_auth_service)
) -> Token:
    """
    Authenticate a user and return an access token.
    """
    token_data = await auth_service.login_user(user_data)
    return Token(**token_data)


@router.post(
    "/forgot-password",
    response_model=MessageResponse
)
async def forgot_password(
    request: PasswordResetRequest,
    auth_service: AuthService = Depends(get_auth_service)
) -> MessageResponse:
    """
    Request a password reset email.
    """
    response_data = await auth_service.forgot_password(request.email)
    return MessageResponse(**response_data)


@router.post(
    "/reset-password",
    response_model=MessageResponse
)
async def reset_password(
    request: PasswordReset,
    auth_service: AuthService = Depends(get_auth_service)
) -> MessageResponse:
    """
    Reset user's password using a reset token.
    """
    response_data = await auth_service.reset_password(
        request.token,
        request.new_password
    )
    return MessageResponse(**response_data)
