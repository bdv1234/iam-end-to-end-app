from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional
from app.models import TaskStatus


class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.TODO


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None


class TaskAssign(BaseModel):
    assignee_id: str


class TaskResponse(TaskBase):
    id: int
    owner_id: str
    assignee_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
