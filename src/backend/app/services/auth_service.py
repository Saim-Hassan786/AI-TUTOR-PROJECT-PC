from typing import Dict, Any
from fastapi import HTTPException, status, Depends
from supabase import Client
from datetime import datetime
from jose import jwt, JWTError # Added imports

from src.backend.app.core.config import settings
from src.backend.app.db.supabase_client import get_supabase_client
from src.backend.app.schemas.auth import UserCreate, UserLogin
from src.backend.app.auth.utils import create_access_token, validate_password


class AuthService:
    def __init__(self, supabase_client: Client, supabase_admin_client: Client):
        self.supabase = supabase_client
        self.supabase_admin = supabase_admin_client


    async def register_user(self, user_data: UserCreate) -> Dict[str, Any]:
        validate_password(user_data.password)
        try:
            # Supabase sign-up
            response = self.supabase.auth.sign_up(
                {
                    "email": user_data.email,
                    "password": user_data.password,
                    "options": {"data": {"username": user_data.username}},
                }
            )

            if response.user:
                profile_data = {
                    "id": response.user.id,
                    "username": user_data.username,
                    "email": user_data.email,
                    "is_verified": response.user.email_confirmed_at is not None,
                    "created_at": datetime.utcnow().isoformat(),
                }

                # Check if profile already exists
                existing_profile = self.supabase_admin.from_("profiles").select("id").eq("id", response.user.id).execute()
                if not existing_profile.data:
                    self.supabase_admin.from_("profiles").insert(profile_data).execute()
                else:
                    self.supabase_admin.from_("profiles").update(profile_data).eq("id", response.user.id).execute()

                return {
                    "message": "User registered successfully. Please check your email for verification.",
                    "user_id": response.user.id,
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User registration failed: No user object returned.",
                )

        except Exception as e:
            if "duplicate key value violates unique constraint" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Account with this email already exists."
                )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Registration failed: {e}"
            )

    async def login_user(self, user_data: UserLogin) -> Dict[str, str]:
        try:
            response = self.supabase.auth.sign_in_with_password(
                {"email": user_data.email, "password": user_data.password}
            )

            if response.user and response.session:
                # Safely get is_verified
                profile_response = self.supabase_admin.from_("profiles").select("is_verified").eq("id", response.user.id).single().execute()
                is_verified = profile_response.data.get("is_verified") if profile_response.data else False

                if not is_verified and response.user.email_confirmed_at:
                    self.supabase_admin.from_("profiles").update({"is_verified": True}).eq("id", response.user.id).execute()

                access_token = create_access_token(data={"sub": response.user.id})
                return {"access_token": access_token, "token_type": "bearer"}
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid login credentials or unverified email.",
                )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Login failed: {e}"
            )

    async def forgot_password(self, email: str) -> Dict[str, str]:
        try:
            self.supabase.auth.reset_password_email(email)
            return {"message": "Password reset email sent successfully. Check your inbox."}
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to send reset email: {e}"
            )

    async def reset_password(self, token: str, new_password: str) -> Dict[str, str]:
        validate_password(new_password)
        try:
            # Decode the token to get the user ID
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.ALGORITHM])
            user_id = payload.get("sub")
            if not user_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid token: User ID not found."
                )

            # Use admin client to update password directly
            user_response = self.supabase_admin.auth.update_user({"password": new_password}, user_id=user_id)

            if user_response.data and user_response.data.user:
                return {"message": "Password updated successfully."}
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Failed to update password. Invalid user ID or token."
                )
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired token."
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Password reset failed: {e}"
            )
