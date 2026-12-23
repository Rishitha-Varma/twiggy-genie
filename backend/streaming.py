from contextvars import ContextVar
from typing import Callable, Optional


event_handler: ContextVar[Optional[Callable]] = ContextVar(
    "event_handler",
    default=None
)


def set_event_handler(handler):

    return event_handler.set(handler)


def reset_event_handler(token):

    event_handler.reset(token)


async def emit_event(event, data):

    handler = event_handler.get()

    if handler is not None:

        await handler(event, data)