from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.constants import DEFAULT_MODEL, DEFAULT_TOOL_VERSION


class TaskStatusSchema(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class TaskCreateSchema(BaseModel):
    title: str
    model: str = DEFAULT_MODEL
    tool_version: str = DEFAULT_TOOL_VERSION

    class Config:
        from_attributes = True


class TaskSchema(BaseModel):
    task_id: str
    title: str | None
    status: TaskStatusSchema
    model: str
    tool_version: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TaskListItemSchema(BaseModel):
    id: int | str
    title: str | None
    status: TaskStatusSchema
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageRoleSchema(str, Enum):
    user = "user"
    assistant = "assistant"
    tool = "tool"


class MessageCreateSchema(BaseModel):
    content: str = Field(..., description="User prompt")
    attachments: list[str] = Field(default_factory=list)


class MessageSchema(BaseModel):
    task_id: str
    role: MessageRoleSchema
    content: str | None
    tool_name: str | None = None
    tool_input: dict[str, Any] | None = None
    tool_output: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class FileMetadataSchema(BaseModel):
    id: int
    task_id: str
    filename: str | None
    content_type: str
    size: int
    created_at: datetime
