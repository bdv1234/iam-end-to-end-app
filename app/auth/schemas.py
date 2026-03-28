"""
Pydantic schemas for authentication operations.
"""

from pydantic import BaseModel, Field
from typing import Optional


class LoginRequest(BaseModel):
    """Username + password sent by the client to get tokens."""
    username: str = Field(..., example="adminuser")
    password: str = Field(..., example="password123")


class TokenResponse(BaseModel):
    """Tokens returned after successful login or refresh."""
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    """Refresh token sent to obtain a new access token."""
    refresh_token: str


class LogoutRequest(BaseModel):
    """Refresh token sent to invalidate the session."""
    refresh_token: str


class RegisterRequest(BaseModel):
    """New user registration data."""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., example="john@example.com")
    first_name: str = Field(..., example="John")
    last_name: str = Field(..., example="Doe")
    password: str = Field(..., min_length=6)


class UserInfo(BaseModel):
    """
    Current user info extracted directly from the JWT token.
    No database lookup needed!
    """
    sub: str                          # Keycloak user ID (UUID)
    preferred_username: str
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    realm_roles: list[str] = []       # e.g. ["admin", "user"]
    client_roles: list[str] = []      # e.g. ["task:create", "task:read"]
