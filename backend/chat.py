from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from fastapi.security import (
    HTTPAuthorizationCredentials
)

from pydantic import BaseModel, Field

from auth import get_current_user, security

from models import User

from sessions import session_manager

from security import sanitize_tool_result


router = APIRouter(
    prefix="/api/chat",
    tags=["Genie Chat"]
)


class ChatRequest(BaseModel):

    session_id: str

    message: str = Field(
        min_length=1,
        max_length=2000
    )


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

        # Use the currently authenticated token.

        conversation.agent.mcp.token = (
            credentials.credentials
        )

        conversation.confirmation.token = (
            credentials.credentials
        )

        result = await conversation.chat(message)

        # Keep internal confirmation data on the server.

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