import uuid
import time
import asyncio

from dataclasses import dataclass, field

from fastapi import HTTPException

from conversation import GenieConversation


SESSION_EXPIRY = 3600

MAX_SESSIONS_PER_USER = 5


@dataclass
class ChatSession:

    session_id: str

    user_id: str

    conversation: GenieConversation

    last_active: float

    lock: asyncio.Lock = field(
        default_factory=asyncio.Lock
    )


class SessionManager:

    def __init__(self):

        self.sessions = {}

        self.lock = asyncio.Lock()


    def cleanup(self):

        current_time = time.time()

        expired_sessions = [
            session_id

            for session_id, session
            in self.sessions.items()

            if (
                current_time - session.last_active
                > SESSION_EXPIRY
            )

            and not session.lock.locked()
        ]

        for session_id in expired_sessions:

            del self.sessions[session_id]


    async def create_session(self, user_id, token):

        conversation = GenieConversation(token)

        await conversation.initialize()

        async with self.lock:

            self.cleanup()

            user_sessions = [
                session

                for session in self.sessions.values()

                if session.user_id == user_id
            ]

            if len(user_sessions) >= MAX_SESSIONS_PER_USER:

                raise HTTPException(
                    status_code=429,
                    detail="Maximum chat sessions reached"
                )

            session_id = str(uuid.uuid4())

            session = ChatSession(
                session_id=session_id,
                user_id=user_id,
                conversation=conversation,
                last_active=time.time()
            )

            self.sessions[session_id] = session

            return session


    def get_session(self, session_id, user_id):

        self.cleanup()

        session = self.sessions.get(session_id)

        if session is None:

            raise HTTPException(
                status_code=404,
                detail="Chat session not found or expired"
            )

        if session.user_id != user_id:

            raise HTTPException(
                status_code=404,
                detail="Chat session not found"
            )

        session.last_active = time.time()

        return session


    def delete_session(self, session_id, user_id):

        session = self.get_session(
            session_id,
            user_id
        )

        if session.lock.locked():

            raise HTTPException(
                status_code=409,
                detail="Chat session is currently busy"
            )

        del self.sessions[session_id]


session_manager = SessionManager()