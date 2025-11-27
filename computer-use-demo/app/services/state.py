import asyncio
import json
from datetime import datetime
from typing import Any

STREAM_SUBSCRIBERS: dict[str, set[asyncio.Queue]] = {}


def register_stream(task_id: str) -> asyncio.Queue:
    queue: asyncio.Queue = asyncio.Queue()

    STREAM_SUBSCRIBERS.setdefault(task_id, set()).add(queue)
    return queue


def unregister_stream(task_id: str, queue: asyncio.Queue):
    STREAM_SUBSCRIBERS.get(task_id, set()).discard(queue)
    if not STREAM_SUBSCRIBERS.get(task_id):
        STREAM_SUBSCRIBERS.pop(task_id, None)


def broadcast_event(task_id: str, event: dict[str, Any]):
    for queue in list(STREAM_SUBSCRIBERS.get(task_id, set())):
        try:
            queue.put_nowait(event)
        except asyncio.QueueFull:
            continue


def default_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()


def format_sse(event):
    return f"data: {json.dumps(event, default=default_serializer)}\n\n"
