"""
Admin Router — Demonstrates programmatic Keycloak management.

This router uses the 'python-keycloak' library to interact with the
Keycloak Admin REST API. Our backend acts as a confidential client with
the 'Service Accounts' feature enabled, giving it permission to manage Keycloak.

All endpoints here require the 'admin' realm role.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from keycloak import KeycloakAdmin, KeycloakOpenIDConnection
from app.config import get_settings
from app.auth.keycloak import require_roles

router = APIRouter(prefix="/admin", tags=["Admin (Keycloak Management)"])
settings = get_settings()


# ==============================================================================
# Helper to get the KeycloakAdmin client
# ==============================================================================
def get_keycloak_admin() -> KeycloakAdmin:
    """
    Creates an authenticated client for the Keycloak Admin API.
    It authenticates using the client ID and secret (Client Credentials Grant).
    Since we enabled "Service Accounts Enabled" in Step 2b, this is allowed!
    """
    conn = KeycloakOpenIDConnection(
        server_url=settings.keycloak_server_url,
        realm_name=settings.keycloak_realm,
        client_id=settings.keycloak_client_id,
        client_secret_key=settings.keycloak_client_secret,
    )
    return KeycloakAdmin(connection=conn)


# ==============================================================================
# Schemas specific to the admin router
# ==============================================================================

class AssignRoleRequest(BaseModel):
    role_name: str


class AddToGroupRequest(BaseModel):
    group_name: str


# ==============================================================================
# Endpoints
# ==============================================================================

@router.get(
    "/users",
    dependencies=[Depends(require_roles(required_realm_roles=["admin"]))],
)
def list_keycloak_users():
    """
    List all users in the 'task-management' realm.
    Only users with the 'admin' role can do this.
    """
    admin_client = get_keycloak_admin()
    try:
        users = admin_client.get_users()
        # Return a simplified view instead of Keycloak's massive raw object
        return [
            {
                "id": u.get("id"),
                "username": u.get("username"),
                "email": u.get("email"),
                "firstName": u.get("firstName"),
                "lastName": u.get("lastName"),
                "enabled": u.get("enabled"),
            }
            for u in users
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch Keycloak users: {str(e)}",
        )


@router.post(
    "/users/{user_id}/roles",
    dependencies=[Depends(require_roles(required_realm_roles=["admin"]))],
)
def assign_realm_role(user_id: str, request: AssignRoleRequest):
    """
    Assign a realm role to a user.
    """
    admin_client = get_keycloak_admin()
    try:
        # First, we have to look up the Role's ID (Keycloak needs the ID, not just the name)
        role = admin_client.get_realm_role(request.role_name)
        
        # Assign it
        # The Keycloak API expects a list of role representations
        admin_client.assign_realm_roles(user_id=user_id, roles=[role])
        return {"message": f"Successfully assigned role '{request.role_name}' to user"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to assign role: {str(e)}",
        )


@router.get(
    "/groups",
    dependencies=[Depends(require_roles(required_realm_roles=["admin"]))],
)
def list_groups():
    """
    List all groups in the realm.
    """
    admin_client = get_keycloak_admin()
    try:
        groups = admin_client.get_groups()
        return [
            {"id": g.get("id"), "name": g.get("name")}
            for g in groups
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch groups: {str(e)}",
        )


@router.post(
    "/users/{user_id}/groups",
    dependencies=[Depends(require_roles(required_realm_roles=["admin"]))],
)
def add_user_to_group(user_id: str, request: AddToGroupRequest):
    """
    Add a user to a group (so they inherit the group's roles).
    """
    admin_client = get_keycloak_admin()
    try:
        # We have to fetch all groups to find the ID of the group the user wants
        groups = admin_client.get_groups()
        group_id = None
        for g in groups:
            if g.get("name") == request.group_name:
                group_id = g.get("id")
                break
                
        if not group_id:
            raise HTTPException(status_code=404, detail=f"Group '{request.group_name}' not found")

        # Add user to the group
        admin_client.group_user_add(user_id=user_id, group_id=group_id)
        return {"message": f"Successfully added user to group '{request.group_name}'"}
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to add user to group: {str(e)}",
        )
