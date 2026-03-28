"""
Authentication router — login, refresh, logout, register, and user info.

These endpoints interact with Keycloak's token and admin endpoints.
The FastAPI app itself does NOT store passwords — Keycloak handles all of that.
"""

from fastapi import APIRouter, HTTPException, Depends, status
import httpx
from loguru import logger
from keycloak import KeycloakAdmin, KeycloakOpenIDConnection
from app.config import get_settings
from app.auth.keycloak import get_current_user, require_roles
from app.auth.schemas import (
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    LogoutRequest,
    RegisterRequest,
    UserInfo,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


# =============================================
# POST /auth/login
# =============================================

@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    """
    Authenticate user and get tokens from Keycloak.

    Flow:
    1. Client sends username + password to THIS endpoint
    2. We forward them to Keycloak's token endpoint (Resource Owner Password Grant)
    3. Keycloak validates credentials and returns tokens
    4. We return the tokens to the client

    The client then includes the access_token in the Authorization header
    for all subsequent requests: `Authorization: Bearer <access_token>`

    Note: Resource Owner Password Grant is used here for simplicity.
    In production, prefer Authorization Code Flow with PKCE.
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            settings.keycloak_token_url,
            data={
                "grant_type": "password",
                "client_id": settings.keycloak_client_id,
                "client_secret": settings.keycloak_client_secret,
                "username": request.username,
                "password": request.password,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

    if response.status_code != 200:
        error_data = response.json()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error_data.get("error_description", "Authentication failed"),
        )

    data = response.json()
    return TokenResponse(
        access_token=data["access_token"],
        refresh_token=data["refresh_token"],
        token_type=data.get("token_type", "Bearer"),
        expires_in=data.get("expires_in", 300),
    )


# =============================================
# POST /auth/refresh
# =============================================

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshRequest):
    """
    Get a new access token using a refresh token.

    Access tokens are SHORT-LIVED (typically 5 minutes).
    Refresh tokens are LONG-LIVED (typically 30 minutes).

    When the access token expires, the client uses the refresh token
    to get a new one WITHOUT asking the user to log in again.

    Flow:
    1. Client sends the refresh_token to this endpoint
    2. We forward it to Keycloak's token endpoint with grant_type=refresh_token
    3. Keycloak issues a NEW access token (and optionally a new refresh token)
    4. We return them to the client
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            settings.keycloak_token_url,
            data={
                "grant_type": "refresh_token",
                "client_id": settings.keycloak_client_id,
                "client_secret": settings.keycloak_client_secret,
                "refresh_token": request.refresh_token,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

    if response.status_code != 200:
        error_data = response.json()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error_data.get("error_description", "Token refresh failed"),
        )

    data = response.json()
    return TokenResponse(
        access_token=data["access_token"],
        refresh_token=data["refresh_token"],
        token_type=data.get("token_type", "Bearer"),
        expires_in=data.get("expires_in", 300),
    )


# =============================================
# POST /auth/logout
# =============================================

@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: LogoutRequest):
    """
    Invalidate the user's session in Keycloak.

    This revokes the refresh token, preventing further token refreshes.
    The access token will still be valid until it expires (stateless),
    but the user cannot get new tokens.

    For immediate access token invalidation, you'd need token introspection
    on every request (less performant) or short token lifetimes.
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            settings.keycloak_logout_url,
            data={
                "client_id": settings.keycloak_client_id,
                "client_secret": settings.keycloak_client_secret,
                "refresh_token": request.refresh_token,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

    if response.status_code not in (200, 204):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Logout failed",
        )


# =============================================
# GET /auth/me
# =============================================

@router.get("/me", response_model=UserInfo)
async def get_me(user: UserInfo = Depends(get_current_user)):
    """
    Return the current user's info from their JWT token.

    This is a PROTECTED endpoint — requires a valid access token.
    The `get_current_user` dependency verifies the token and extracts user info.

    No database call needed — all info comes from the JWT payload.
    """
    return user


# =============================================
# POST /auth/register
# =============================================

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_user(request: RegisterRequest):
    """
    Register a new user in Keycloak.
    """
    logger.info(f"📥 Register request received for username='{request.username}'")

    try:
        logger.debug(f"Connecting to Keycloak Admin API at: {settings.keycloak_server_url}")
        logger.debug(f"Using realm: {settings.keycloak_realm}, client_id: {settings.keycloak_client_id}")

        # Connect to Keycloak Admin API using our client credentials
        conn = KeycloakOpenIDConnection(
            server_url=settings.keycloak_server_url,
            realm_name=settings.keycloak_realm,
            client_id=settings.keycloak_client_id,
            client_secret_key=settings.keycloak_client_secret,
        )
        keycloak_admin = KeycloakAdmin(connection=conn)
        logger.debug("✅ Keycloak Admin connection established")

        # Create the user
        logger.debug(f"Sending create_user request for '{request.username}' to Keycloak...")
        user_id = keycloak_admin.create_user(
            {
                "username": request.username,
                "email": request.email,
                "firstName": request.first_name,
                "lastName": request.last_name,
                "enabled": True,
                "credentials": [
                    {
                        "type": "password",
                        "value": request.password,
                        "temporary": False,
                    }
                ],
            }
        )
        logger.success(f"✅ User '{request.username}' created in Keycloak with ID: {user_id}")

        # -------------------------------------------------------
        # 🔑 FIX: Assign the default 'user' realm role
        # Without this, the newly registered user has ZERO roles
        # and will get 403 Forbidden on every protected endpoint!
        # -------------------------------------------------------
        user_realm_role = keycloak_admin.get_realm_role("user")
        keycloak_admin.assign_realm_roles(user_id=user_id, roles=[user_realm_role])
        logger.info(f"✅ Assigned default 'user' role to '{request.username}'")

        return {"message": f"User '{request.username}' registered successfully"}

    except Exception as e:
        # This logs the FULL traceback — extremely useful for debugging!
        logger.exception(f"❌ Registration failed for '{request.username}': {e}")
        error_msg = str(e)
        if "409" in error_msg or "exists" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"User '{request.username}' already exists",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Registration failed: {error_msg}",
        )


# =============================================
# DELETE /auth/users/{user_id}
# =============================================

@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    _: UserInfo = Depends(require_roles(required_realm_roles=["admin"])),
):
    """
    Delete a user from Keycloak by their Keycloak user ID (UUID).

    Only users with the 'admin' realm role can do this.

    Under the hood, python-keycloak calls:
        DELETE /admin/realms/{realm}/users/{user_id}

    You can get a user's ID from:
        - The response of GET /admin/users
        - The 'sub' field in the user's JWT token (GET /auth/me)
    """
    logger.info(f"🗑️  Delete user request for user_id='{user_id}'")

    try:
        conn = KeycloakOpenIDConnection(
            server_url=settings.keycloak_server_url,
            realm_name=settings.keycloak_realm,
            client_id=settings.keycloak_client_id,
            client_secret_key=settings.keycloak_client_secret,
        )
        keycloak_admin = KeycloakAdmin(connection=conn)

        # This calls: DELETE /admin/realms/{realm}/users/{user_id}
        keycloak_admin.delete_user(user_id=user_id)

        logger.success(f"✅ User '{user_id}' deleted from Keycloak")
        # 204 No Content — no response body on successful delete

    except Exception as e:
        logger.exception(f"❌ Failed to delete user '{user_id}': {e}")
        error_msg = str(e)
        if "404" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User '{user_id}' not found in Keycloak",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to delete user: {error_msg}",
        )
