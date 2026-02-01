from __future__ import annotations
from pydantic import BaseModel, EmailStr, ConfigDict
from pydantic import Field
from typing import Optional
from datetime import datetime

# Request Schemas
class UserCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters long.")

class UserLogin(BaseModel):
    model_config = ConfigDict(extra='forbid')
    email: EmailStr
    password: str

class PasswordResetRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    email: EmailStr

class PasswordReset(BaseModel):
    model_config = ConfigDict(extra='forbid')
    token: str
    new_password: str = Field(..., min_length=8, description="New password must be at least 8 characters long.")

# Response Schemas
class Token(BaseModel):
    model_config = ConfigDict(extra='forbid')
    access_token: str
    token_type: str

class User(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str
    username: str
    email: EmailStr
    is_verified: bool
    created_at: datetime

class UserProfile(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str
    username: str
    email: EmailStr
    is_verified: bool
    created_at: datetime
    updated_at: datetime | None = None

class UserRegistrationResponse(BaseModel):
    model_config = ConfigDict(extra='forbid')
    message: str
    user_id: str

class MessageResponse(BaseModel):
    model_config = ConfigDict(extra='forbid')
    message: str

