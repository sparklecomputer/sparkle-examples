"""A backend between your UI and Sparkle. The API key stays here."""

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel
from sparklecomputer import AsyncSparkle, SparkleError, SparkleSignatureError, webhooks
from sparklecomputer.types import (
    Conversation,
    ConversationEndedEvent,
    Event,
    MomentDetectedEvent,
    TurnInput,
)

load_dotenv()
logger = logging.getLogger("uvicorn.error")

WEBHOOK_SECRET = os.environ["SPARKLE_WEBHOOK_SECRET"]


class State(TypedDict):
    sparkle: AsyncSparkle


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[State]:
    async with AsyncSparkle(timeout=10) as sparkle:
        yield {"sparkle": sparkle}


app = FastAPI(lifespan=lifespan)


def get_sparkle(request: Request) -> AsyncSparkle:
    client: AsyncSparkle = request.state.sparkle
    return client


Sparkle = Annotated[AsyncSparkle, Depends(get_sparkle)]


@app.exception_handler(SparkleError)
async def sparkle_failed(_: Request, error: SparkleError) -> JSONResponse:
    logger.error("Sparkle answered %s %s: %s", error.status, error.code, error)
    return JSONResponse({"detail": "The request to Sparkle failed"}, status_code=502)


class NewConversation(BaseModel):
    title: str


class StartedConversation(BaseModel):
    id: str
    started_at: datetime


@app.post("/conversations", status_code=201)
async def create_conversation(new: NewConversation, sparkle: Sparkle) -> StartedConversation:
    created = await sparkle.conversations.create(title=new.title)
    conversation = created.conversation
    return StartedConversation(id=conversation.id, started_at=conversation.started_at)


@app.post("/conversations/{conversation_id}/turns", status_code=202)
async def send_turns(conversation_id: str, turns: list[TurnInput], sparkle: Sparkle) -> None:
    await sparkle.conversations.turns.send(conversation_id, turns)


@app.post("/conversations/{conversation_id}/end", status_code=204)
async def end_conversation(conversation_id: str, sparkle: Sparkle) -> None:
    await sparkle.conversations.end(conversation_id)


async def get_conversation(conversation_id: str, sparkle: Sparkle) -> Conversation:
    """Fails an unknown conversation while the response can still be an error."""
    return await sparkle.conversations.get(conversation_id)


@app.get("/conversations/{conversation_id}/events", response_class=EventSourceResponse)
async def relay_events(
    conversation: Annotated[Conversation, Depends(get_conversation)],
    sparkle: Sparkle,
    last_event_id: Annotated[str | None, Header()] = None,
) -> AsyncIterator[ServerSentEvent]:
    async with sparkle.conversations.stream(conversation.id, last_event_id=last_event_id) as stream:
        async for event in stream:
            # The browser sends this id back when it reconnects, which resumes the stream.
            yield ServerSentEvent(data=event, event=event.type, id=stream.last_event_id)


# One process's memory. In production, insert the id under a unique constraint instead.
handled_events: set[str] = set()


@app.post("/webhooks/sparkle", status_code=204)
async def receive_webhook(request: Request, background: BackgroundTasks) -> None:
    try:
        event = webhooks.verify(await request.body(), request.headers, WEBHOOK_SECRET)
    except SparkleSignatureError as error:
        raise HTTPException(400, "invalid signature") from error
    if event.id in handled_events:
        return
    handled_events.add(event.id)
    # Runs after the response: Sparkle retries a webhook that takes over 30 seconds to answer.
    background.add_task(handle_event, event)


def handle_event(event: Event) -> None:
    match event:
        case MomentDetectedEvent(data=moment):
            logger.info("%s: %s", moment.kind, moment.text)
        case ConversationEndedEvent(data=ended):
            logger.info("ended with %d moments", ended.summary.moments_count)
