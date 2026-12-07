"""A phone support agent that offers a person when nobody on the call has the answer."""

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    CloseEvent,
    ConversationItemAddedEvent,
    JobContext,
    inference,
)
from livekit.agents.llm import ChatMessage
from sparklecomputer.types import Moment

from sparkle_call import SparkleCall

load_dotenv()

INSTRUCTIONS = """
You answer the phone for Harbor Bikes, a bicycle rental shop. A day costs 20 dollars and the shop
is open from 9 to 6. That is all you know: when asked for anything else, say you don't know.
If the caller accepts an offer to talk to a person, say you are putting them through.
Answer in one or two short spoken sentences, without formatting.
"""
OFFER = "Someone at the shop can check that. Would you like me to put you through?"


def connect_sparkle(session: AgentSession[None]) -> SparkleCall:
    """Sends what both sides say to Sparkle, and speaks the offer on the first knowledge gap."""
    offered = False

    async def offer_person(moment: Moment) -> None:
        nonlocal offered
        # Once per call: the offer is itself a turn, and must not lead to another offer.
        if not offered:
            offered = True
            # LiveKit holds the speech until the caller stops talking.
            session.say(OFFER)

    call = SparkleCall("Harbor Bikes call", ["knowledge_gap"], offer_person)

    @session.on("conversation_item_added")
    def on_item(event: ConversationItemAddedEvent) -> None:
        message = event.item
        if not isinstance(message, ChatMessage) or message.role not in ("user", "assistant"):
            return
        call.add_turn(
            "caller" if message.role == "user" else "agent",
            message.text_content or "",
            started_at=message.metrics.get("started_speaking_at", message.created_at),
            ended_at=message.metrics.get("stopped_speaking_at", event.created_at),
        )

    return call


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    session: AgentSession[None] = AgentSession(
        stt=inference.STT("deepgram/nova-3", language="en"),
        llm=inference.LLM("openai/gpt-4.1-mini"),
        tts=inference.TTS("cartesia/sonic-3", voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"),
    )
    call = connect_sparkle(session)

    # Runs after the session has closed, so the last turn is already queued.
    ctx.add_shutdown_callback(call.end)

    # Without this, the job outlives the call until LiveKit closes the empty room.
    @session.on("close")
    def on_close(event: CloseEvent) -> None:
        ctx.shutdown(event.reason.value)

    await session.start(Agent(instructions=INSTRUCTIONS), room=ctx.room)
    session.generate_reply(instructions="Greet the caller and ask how you can help.")
