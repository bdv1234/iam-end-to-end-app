"""
Tasks Router — Demonstrates Role-Based Access Control (RBAC).

Each endpoint here is protected by the `require_roles` dependency.
This ensures only users with the correct Keycloak roles can perform actions.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Task
from app.schemas import TaskCreate, TaskUpdate, TaskAssign, TaskResponse
from app.auth.keycloak import require_roles, UserInfo

router = APIRouter(prefix="/tasks", tags=["Tasks"])


# =====================================================================
# CREATE TASK
# Required: "user" (realm role) AND "task:create" (client role)
# =====================================================================

@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(
            require_roles(
                required_realm_roles=["user"],
                required_client_roles=["task:create"],
            )
        )
    ],
)
def create_task(
    task_in: TaskCreate,
    db: Session = Depends(get_db),
    # By convention, if you need the user object, you can just inject it.
    # The `require_roles` above already ensured they are authorized!
    # But here we use `require_roles` directly to capture the user.
    user: UserInfo = Depends(
        require_roles(
            required_realm_roles=["user"], required_client_roles=["task:create"]
        )
    ),
):
    """
    Create a new task.
    The task `owner_id` is automatically set to the Keycloak user's UUID (`user.sub`).
    """
    new_task = Task(
        title=task_in.title,
        description=task_in.description,
        status=task_in.status,
        owner_id=user.sub,  # THIS IS THE KEYCLOAK UUID!
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task


# =====================================================================
# LIST TASKS
# Required: "user" (realm role) AND "task:read" (client role)
# =====================================================================

@router.get(
    "",
    response_model=list[TaskResponse],
    dependencies=[
        Depends(
            require_roles(
                required_realm_roles=["user"], required_client_roles=["task:read"]
            )
        )
    ],
)
def list_tasks(
    db: Session = Depends(get_db),
    user: UserInfo = Depends(
        require_roles(
            required_realm_roles=["user"], required_client_roles=["task:read"]
        )
    ),
):
    """
    List tasks.
    
    Data filtering based on roles:
    - If you are a 'manager' or 'admin', you can see ALL tasks.
    - If you are a regular 'user', you only see tasks you own OR are assigned to.
    """
    query = db.query(Task)

    if "manager" in user.realm_roles or "admin" in user.realm_roles:
        # Managers and Admins see everything
        return query.all()
    else:
        # Regular users only see their own tasks
        return query.filter((Task.owner_id == user.sub) | (Task.assignee_id == user.sub)).all()


# =====================================================================
# ASSIGN TASK
# Required: "manager" (realm role) AND "task:assign" (client role)
# =====================================================================

@router.put(
    "/{task_id}/assign",
    response_model=TaskResponse,
    dependencies=[
        Depends(
            require_roles(
                required_realm_roles=["manager"],
                required_client_roles=["task:assign"],
            )
        )
    ],
)
def assign_task(
    task_id: int,
    assignment: TaskAssign,
    db: Session = Depends(get_db),
):
    """
    Assign a task to a user.
    Only users with the 'manager' role can do this!
    """
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.assignee_id = assignment.assignee_id
    db.commit()
    db.refresh(task)
    return task


# =====================================================================
# DELETE TASK
# Required: "admin" (realm role) AND "task:delete" (client role)
# =====================================================================

@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[
        Depends(
            require_roles(
                required_realm_roles=["admin"], required_client_roles=["task:delete"]
            )
        )
    ],
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
):
    """
    Delete a task.
    Only users with the 'admin' role can do this!
    """
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    db.delete(task)
    db.commit()
