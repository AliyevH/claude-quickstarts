import asyncio
import os
from datetime import datetime
from typing import AsyncIterator
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db import (
    Task,
    ensure_task_exists,
    get_db,
    get_messages,
    insert_message,
    insert_task,
)
from app.schemas import (
    MessageCreateSchema,
    MessageRoleSchema,
    MessageSchema,
    TaskCreateSchema,
    TaskListItemSchema,
    TaskSchema,
    TaskStatusSchema,
)
from app.services.agent_runner import run_claude_agent
from app.services.state import format_sse, register_stream, unregister_stream

app = FastAPI(title="Computer Use Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# flake8: noqa: B008
@app.post("/tasks", response_model=TaskSchema, status_code=201)
async def create_task(payload: TaskCreateSchema, db: Session = Depends(get_db)):
    task_id = uuid4().hex
    now = datetime.utcnow()

    task = TaskSchema(
        task_id=task_id,
        title=payload.title,
        status=TaskStatusSchema.pending,
        model=payload.model,
        tool_version=payload.tool_version,
        created_at=now,
        updated_at=now,
    )

    insert_task(db, task)

    return task


# flake8: noqa: B008
@app.get("/tasks")
async def list_tasks(db: Session = Depends(get_db)):
    tasks_list = []

    tasks = db.query(Task.task_id, Task.title, Task.status, Task.updated_at).all()

    for t in tasks:
        tasks_list.append(
            TaskListItemSchema(
                id=t.task_id, title=t.title, status=t.status, updated_at=t.updated_at
            )
        )
    return tasks_list


# flake8: noqa: B008
@app.get("/tasks/{task_id}", response_model=TaskSchema)
def get_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.task_id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.get("/tasks/{task_id}/messages", response_model=list[MessageSchema])
async def get_message(task_id: str):
    ensure_task_exists(task_id)
    messages = get_messages(task_id)
    return messages


# flake8: noqa: B008
@app.post("/tasks/{task_id}/messages", response_model=MessageSchema, status_code=201)
async def post_message(
    task_id: str, payload: MessageCreateSchema, db: Session = Depends(get_db)
):
    ensure_task_exists(task_id)

    msg = MessageSchema(
        task_id=task_id,
        role=MessageRoleSchema.user,
        content=payload.content,
        created_at=datetime.utcnow(),
    )

    insert_message(db=db, msg=msg)

    asyncio.create_task(
        run_claude_agent(
            task_id,
            api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        )
    )
    return msg


# flake8: noqa: B008
@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.task_id == task_id).first()
    if task:
        db.delete(task)
        db.commit()


@app.get("/tasks/{task_id}/stream")
async def stream_events(task_id: str):
    task = ensure_task_exists(task_id)
    queue = register_stream(task_id)

    async def event_generator() -> AsyncIterator[str]:
        try:
            # optional: replay current task state/history
            yield format_sse({"type": "task", "payload": task})

            for message in get_messages(task_id=task_id):
                yield format_sse({"type": "message", "payload": message})
            while True:
                event = await queue.get()
                yield format_sse(event)
        except asyncio.CancelledError:
            raise
        finally:
            unregister_stream(task_id, queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
