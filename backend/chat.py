import asyncio
import json
import logging
from streaming import (
    set_event_handler,
    reset_event_handler
)
from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from fastapi.responses import StreamingResponse

from fastapi.security import (
    HTTPAuthorizationCredentials
)

from pydantic import BaseModel, Field

from auth import get_current_user, security

from models import User

from sessions import session_manager

from security import sanitize_tool_result


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/chat",
    tags=["Genie Chat"]
)


# Chat request schema

class ChatRequest(BaseModel):

    session_id: str

    message: str = Field(
        min_length=1,
        max_length=2000
    )


# Create chat session

@router.post("/session")
async def create_chat_session(

    user: User = Depends(get_current_user),

    credentials: HTTPAuthorizationCredentials = Depends(
        security
    )

):

    session = await session_manager.create_session(
        user.id,
        credentials.credentials
    )

    return {
        "message": "Chat session created",
        "session_id": session.session_id
    }


# Normal chat endpoint

@router.post("/message")
async def send_message(

    data: ChatRequest,

    user: User = Depends(get_current_user),

    credentials: HTTPAuthorizationCredentials = Depends(
        security
    )

):

    session = session_manager.get_session(
        data.session_id,
        user.id
    )

    message = data.message.strip()

    if not message:

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    async with session.lock:

        conversation = session.conversation

        # Refresh authentication tokens

        conversation.agent.mcp.token = (
            credentials.credentials
        )

        conversation.confirmation.token = (
            credentials.credentials
        )

        result = await conversation.chat(message)

        pending = (
            conversation.confirmation.pending
            is not None
        )

        return {

            "session_id": data.session_id,

            "response": result["response"],

            "tool_calls": sanitize_tool_result(
                result.get("tool_calls", [])
            ),

            "metrics": result.get("metrics", {}),

            "awaiting_confirmation": pending,

            "awaiting_second_confirmation": (
                conversation.confirmation.stage
                == "SECOND_CONFIRMATION"
            ),

            "order": result.get("order")

        }


# Reset chat session

@router.post("/session/{session_id}/reset")
async def reset_chat_session(

    session_id: str,

    user: User = Depends(get_current_user)

):

    session = session_manager.get_session(
        session_id,
        user.id
    )

    async with session.lock:

        session.conversation.reset()

    return {
        "message": "Conversation history cleared"
    }


# Delete chat session

@router.delete("/session/{session_id}")
async def delete_chat_session(

    session_id: str,

    user: User = Depends(get_current_user)

):

    session_manager.delete_session(
        session_id,
        user.id
    )

    return {
        "message": "Chat session deleted"
    }


# Format Server-Sent Events

def sse_event(event, data):

    return (
        f"event: {event}\n"
        f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
    )


# Streaming chat endpoint

@router.post("/stream")
async def stream_chat_message(

    data: ChatRequest,

    user: User = Depends(get_current_user),

    credentials: HTTPAuthorizationCredentials = Depends(
        security
    )

):

    session = session_manager.get_session(
        data.session_id,
        user.id
    )

    message = data.message.strip()

    if not message:

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    token = credentials.credentials

    async def event_generator():

        queue = asyncio.Queue()

        streamed_text = ""

        async def event_callback(event, payload):

            await queue.put(
                (event, payload)
            )

        async def run_conversation():

            handler_token = set_event_handler(
                event_callback
            )

            try:

                return await conversation.chat(
                    message
                )

            finally:

                reset_event_handler(
                    handler_token
                )

        try:

            async with session.lock:

                conversation = session.conversation

                conversation.agent.mcp.token = token

                conversation.confirmation.token = token

                yield sse_event(
                    "start",
                    {
                        "session_id": data.session_id,
                        "message": "Request received"
                    }
                )

                yield sse_event(
                    "status",
                    {
                        "message": "Genie is processing..."
                    }
                )

                task = asyncio.create_task(
                    run_conversation()
                )

                try:

                    while (
                        not task.done()
                        or not queue.empty()
                    ):

                        try:

                            event, payload = (
                                await asyncio.wait_for(
                                    queue.get(),
                                    timeout=0.5
                                )
                            )

                        except asyncio.TimeoutError:

                            if not task.done():

                                yield sse_event(
                                    "heartbeat",
                                    {
                                        "message":
                                            "Processing..."
                                    }
                                )

                            continue

                        if event == "text":

                            streamed_text += payload.get(
                                "content",
                                ""
                            )

                        elif event == "text_reset":

                            streamed_text = ""

                        yield sse_event(
                            event,
                            payload
                        )

                    result = await task

                finally:

                    if not task.done():

                        task.cancel()

                        try:

                            await task

                        except asyncio.CancelledError:

                            pass

                response = result.get(
                    "response",
                    ""
                )

                # Controller-generated responses may not
                # originate from the LLM stream.

                if streamed_text != response:

                    if streamed_text:

                        yield sse_event(
                            "text_reset",
                            {}
                        )

                    yield sse_event(
                        "text",
                        {
                            "content": response
                        }
                    )

                confirmation = conversation.confirmation

                tool_calls = sanitize_tool_result(
                    result.get("tool_calls", [])
                )

                yield sse_event(
                    "complete",
                    {
                        "session_id": data.session_id,

                        "response": response,

                        "tool_calls": tool_calls,

                        "metrics": result.get(
                            "metrics",
                            {}
                        ),

                        "awaiting_confirmation": (
                            confirmation.pending
                            is not None
                        ),

                        "awaiting_second_confirmation": (
                            confirmation.stage
                            == "SECOND_CONFIRMATION"
                        ),

                        "order": result.get("order")
                    }
                )

        except asyncio.CancelledError:

            raise

        except Exception:

            logger.exception(
                "Streaming chat request failed"
            )

            yield sse_event(
                "error",
                {
                    "message":
                        "Unable to complete the request. "
                        "Check your cart and orders "
                        "before retrying."
                }
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )