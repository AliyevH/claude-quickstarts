from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import Column, DateTime, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.constants import DEFAULT_MODEL, DEFAULT_TOOL_VERSION
from app.schemas import MessageSchema, TaskSchema

DATABASE_URL = "sqlite:///./app.db"


engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

Base = declarative_base()
Base.metadata.create_all(bind=engine)


class Message(Base):
    __tablename__ = "message"

    id = Column(Integer, primary_key=True, autoincrement=True, unique=True)
    task_id = Column(String)
    role = Column(String)
    content = Column(String, default=None)
    tool_name = Column(String, default=None)
    tool_input = Column(String, default=None)
    tool_output = Column(String, default=None)
    created_at = Column(DateTime, default=datetime.utcnow)


class Task(Base):
    __tablename__ = "task"

    id = Column(Integer, primary_key=True, autoincrement=True, unique=True)
    task_id = Column(String)
    title = Column(String)
    status = Column(String)
    model = Column(String, default=DEFAULT_MODEL)
    tool_version = Column(String, default=DEFAULT_TOOL_VERSION)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_task_exists(task_id: str) -> dict:
    with SessionLocal() as db:
        task = db.query(Task).filter(Task.task_id == task_id).first()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task = TaskSchema.from_orm(task).dict()

    return task


def insert_message(db: Session, msg: MessageSchema):
    message = Message(
        task_id=msg.task_id,
        role=msg.role,
        content=msg.content,
        tool_name=msg.tool_name,
        tool_input=msg.tool_input,
        tool_output=msg.tool_output,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def insert_task(db: Session, task: TaskSchema):
    task = Task(
        task_id=task.task_id,
        title=task.title,
        status=task.status,
        model=task.model,
        tool_version=task.tool_version,
    )

    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_messages(task_id):
    with SessionLocal() as db:
        messages = db.query(Message).filter(Message.task_id == task_id).all()
    return messages
