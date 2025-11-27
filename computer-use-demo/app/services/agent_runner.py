import datetime

from app.constants import DEFAULT_TOOL_VERSION
from app.db import ensure_task_exists, get_messages
from app.services.state import broadcast_event
from computer_use_demo.loop import APIProvider, sampling_loop


def serialize_message(message):
    """
    Convert a message object or dict to JSON-serializable dict for sampling_loop.
    """
    # if it's a Pydantic model
    if hasattr(message, "model_dump"):
        data = message.model_dump()
    else:
        data = dict(message)  # assume dict-like

    # recursively convert datetime to string
    def convert(o):
        if isinstance(o, datetime.datetime):
            return o.isoformat()
        if isinstance(o, dict):
            return {k: convert(v) for k, v in o.items()}
        if isinstance(o, list):
            return [convert(i) for i in o]
        return o

    return convert(data)


async def run_claude_agent(task_id: str, api_key: str):
    task = ensure_task_exists(task_id=task_id)

    def output_callback(content_block):
        broadcast_event(task_id, {"type": "message", "payload": content_block})

    def tool_output_callback(result, tool_id):
        broadcast_event(task_id, {"type": "tool_result", "payload": result})

    def api_response_callback(request, response, error):
        if error:
            pass

    serialized_messages = []
    for m in get_messages(task_id):
        serialized_messages.append({"role": m.role, "content": m.content})

    await sampling_loop(
        model=task["model"],
        provider=APIProvider.ANTHROPIC,
        system_prompt_suffix="",
        messages=serialized_messages,
        output_callback=output_callback,
        tool_output_callback=tool_output_callback,
        api_response_callback=api_response_callback,
        api_key=api_key,
        only_n_most_recent_images=3,
        max_tokens=4096,
        tool_version=DEFAULT_TOOL_VERSION,
    )
