"""
SQLAlchemy models for the Task Management application.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Enum as SAEnum
from sqlalchemy.sql import func
from app.database import Base
import enum


class TaskStatus(str, enum.Enum):
    """Possible states for a task."""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class Task(Base):
    """
    Task model — represents a unit of work.

    Columns:
        id          : auto-incremented primary key
        title       : short name of the task
        description : detailed description
        status      : todo / in_progress / done
        owner_id    : Keycloak user ID who created the task
        assignee_id : Keycloak user ID the task is assigned to (nullable)
        created_at  : timestamp when the task was created
        updated_at  : timestamp of last update
    """
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(
        SAEnum(TaskStatus, values_callable=lambda e: [x.value for x in e]),
        nullable=False,
        default=TaskStatus.TODO,
    )
    
    # 🧠 IAM Connection:
    # Instead of storing usernames, we store the Keycloak User ID (UUID strings).
    # 'owner_id' is the person who created the task.
    # 'assignee_id' is the person working on it.
    owner_id = Column(String(255), nullable=False, index=True)       
    assignee_id = Column(String(255), nullable=True, index=True)     
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    def __repr__(self):
        return f"<Task(id={self.id}, title='{self.title}', status='{self.status}')>"
