"""
Keycloak authentication module — the heart of the IAM integration.

This module handles:
1. Fetching Keycloak's public keys (JWKS) to verify JWT signatures
2. Decoding and validating access tokens
3. Extracting user info and roles from token claims
4. FastAPI dependencies for protecting endpoints

============================================================
HOW JWT VERIFICATION WORKS
============================================================

When a user logs in through Keycloak, they get an ACCESS TOKEN (a JWT).
On every API request, the client sends this token in the Authorization header.

Our API does NOT call Keycloak to verify every request. Instead:
1. We fetch Keycloak's PUBLIC KEYS once (and cache them)
2. We verify the JWT SIGNATURE locally using those public keys
3. We check EXPIRATION, ISSUER, and other claims
4. We extract ROLES from the token payload

This is fast and scalable — no round-trip to Keycloak per request.

============================================================
TOKEN STRUCTURE (Keycloak JWT payload)
============================================================

{
  "sub": "user-uuid",             ← Unique user ID
  "preferred_username": "john",
  "email": "john@example.com",
  "realm_access": {
    "roles": ["user", "manager"]  ← REALM ROLES
  },
  "resource_access": {
    "task-api": {                 ← CLIENT-SPECIFIC ROLES
      "roles": ["task:create", "task:read"]
    }
  },
  "iss": "http://localhost:8080/realms/task-management",
  "exp": 1710000000,
  "iat": 1709999700
}
============================================================
"""

import httpx
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from app.config import get_settings
from app.auth.schemas import UserInfo

settings = get_settings()

# FastAPI security scheme — extracts "Bearer <token>" from the Authorization header
bearer_scheme = HTTPBearer(auto_error=True)


# =============================================
# 1. JWKS — Fetch Keycloak's Public Keys
# =============================================

_jwks_cache: Optional[dict] = None


async def get_jwks() -> dict:
    """
    Fetch the JSON Web Key Set from Keycloak.

    JWKS contains the PUBLIC KEYS used to verify JWT signatures.
    We cache the result to avoid fetching on every request.

    The JWKS endpoint is:
      GET {keycloak_url}/realms/{realm}/protocol/openid-connect/certs

    Returns a dict like:
      {
        "keys": [
          {"kty": "RSA", "kid": "abc123", "n": "...", "e": "AQAB", ...},
          ...
        ]
      }
    """
    global _jwks_cache
    if _jwks_cache is not None:
        return _jwks_cache

    async with httpx.AsyncClient() as client:
        response = await client.get(settings.keycloak_jwks_url)
        response.raise_for_status()
        _jwks_cache = response.json()
        return _jwks_cache


def clear_jwks_cache():
    """Clear cached JWKS (useful after Keycloak key rotation)."""
    global _jwks_cache
    _jwks_cache = None


# =============================================
# 2. JWT Verification
# =============================================

async def verify_token(token: str) -> dict:
    """
    Verify and decode a Keycloak JWT access token.

    Steps:
    1. Fetch JWKS from Keycloak (cached)
    2. Find the key matching the token's 'kid' (Key ID) header
    3. Verify the signature using that public key
    4. Check expiration and issuer
    5. Return the decoded payload (claims)

    Raises HTTPException 401 if the token is invalid.
    """
    try:
        # Step 1: Get Keycloak's public keys
        jwks = await get_jwks()

        # Step 2: Read the token header to find which key was used to sign it
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")

        if not kid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token header missing 'kid' (Key ID)",
            )

        # Step 3: Find the matching key in JWKS
        rsa_key = None
        for key in jwks.get("keys", []):
            if key["kid"] == kid:
                rsa_key = key
                break

        if rsa_key is None:
            # Key not found — maybe Keycloak rotated keys. Clear cache and retry.
            clear_jwks_cache()
            jwks = await get_jwks()
            for key in jwks.get("keys", []):
                if key["kid"] == kid:
                    rsa_key = key
                    break

        if rsa_key is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unable to find matching key in Keycloak JWKS",
            )

        # Step 4: Verify signature + decode the payload
        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=["RS256"],
            issuer=settings.keycloak_issuer,
            options={
                "verify_aud": False,  # Keycloak doesn't always set 'aud' for access tokens
                "verify_exp": True,
                "verify_iss": True,
            },
        )

        return payload

    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token verification failed: {str(e)}",
        )
    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cannot reach Keycloak to verify token: {str(e)}",
        )


# =============================================
# 3. Role Extraction
# =============================================

def extract_roles(payload: dict) -> tuple[list[str], list[str]]:
    """
    Extract realm roles and client roles from a decoded JWT payload.

    Keycloak stores roles in two locations:

    1. realm_access.roles — realm-level roles (e.g., admin, user)
       These are broad access levels applied across all clients.

    2. resource_access.<client_id>.roles — client-specific roles
       These are fine-grained permissions for a specific application.

    Returns:
        (realm_roles, client_roles) — two lists of role names
    """
    # Realm roles
    realm_access = payload.get("realm_access", {})
    realm_roles = realm_access.get("roles", [])

    # Client roles (specific to our application)
    resource_access = payload.get("resource_access", {})
    client_access = resource_access.get(settings.keycloak_client_id, {})
    client_roles = client_access.get("roles", [])

    return realm_roles, client_roles


# =============================================
# 4. FastAPI Dependencies
# =============================================

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> UserInfo:
    """
    FastAPI dependency — extracts and validates the current user from the JWT.

    Usage:
        @router.get("/protected")
        async def protected_route(user: UserInfo = Depends(get_current_user)):
            return {"hello": user.preferred_username}
    """
    token = credentials.credentials
    payload = await verify_token(token)

    realm_roles, client_roles = extract_roles(payload)

    return UserInfo(
        sub=payload.get("sub", ""),
        preferred_username=payload.get("preferred_username", ""),
        email=payload.get("email"),
        first_name=payload.get("given_name"),
        last_name=payload.get("family_name"),
        realm_roles=realm_roles,
        client_roles=client_roles,
    )


def require_roles(
    required_realm_roles: list[str] | None = None,
    required_client_roles: list[str] | None = None,
):
    """
    Factory function — creates a dependency that enforces specific roles.

    This is the core RBAC mechanism:
    - Check if the user has ALL required realm roles
    - Check if the user has ALL required client roles
    - If any are missing → 403 Forbidden

    Usage:
        @router.delete("/tasks/{task_id}")
        async def delete_task(
            task_id: int,
            user: UserInfo = Depends(require_roles(
                required_realm_roles=["admin"],
                required_client_roles=["task:delete"],
            )),
        ):
            ...
    """

    async def _check_roles(
        user: UserInfo = Depends(get_current_user),
    ) -> UserInfo:
        # Check realm roles
        if required_realm_roles:
            missing = set(required_realm_roles) - set(user.realm_roles)
            if missing:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Missing required realm roles: {', '.join(missing)}",
                )

        # Check client roles
        if required_client_roles:
            missing = set(required_client_roles) - set(user.client_roles)
            if missing:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Missing required client roles: {', '.join(missing)}",
                )

        return user

    return _check_roles
