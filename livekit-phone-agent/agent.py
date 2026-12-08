"""A phone agent that hands the call to a person, and notices when a promised transfer never starts."""

import asyncio
import logging
import os
import time

import aiohttp
from dotenv import load_dotenv
from livekit import api, rtc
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
from livekit.agents.voice import SpeechHandle
from sparklecomputer.types import Moment

from sparkle_call import SparkleCall
from transfer_watch import TransferWatch

load_dotenv()

logger = logging.getLogger(__name__)

INSTRUCTIONS = """
You answer the phone for Harbor Bikes, a bicycle rental shop. A day costs 20 dollars and the shop
is open from 9 to 6. That is all you know: when asked for anything else, say you don't know.
When the caller asks for a person, say only that you are transferring them now. The phone system
does the rest. If the caller accepts a callback, ask what time suits them and confirm it.
Answer in one or two short spoken sentences, without formatting.
"""
RETRYING = "Sorry, you're still with me. I'm trying that transfer again now."
OFFER_CALLBACK = "I'm sorry, I couldn't reach anyone. Would you like someone to call you back?"

# Seconds the caller waits after hearing about a transfer before the agent steps in.
TRANSFER_TIMEOUT = 10
# After an outage, Sparkle catches up on what was said: by then the call has moved on.
STALE_AFTER = 30

TRANSFER_TO = os.getenv("TRANSFER_TO", "")
# Loses transfers on purpose: "once" loses them until the agent tries again, "always" loses them all.
DROP_TRANSFERS = os.getenv("DROP_TRANSFERS", "")


def connect_sparkle(ctx: JobContext, session: AgentSession[None]) -> SparkleCall:
    """Sends what both sides say to Sparkle, and acts on the two moments about a transfer."""
    # The event loop drops a task nobody holds on to.
    hand_offs: set[asyncio.Task[None]] = set()

    def start_hand_off(after: SpeechHandle | None, retrying: bool = False) -> None:
        task = asyncio.create_task(hand_off(after, retrying))
        hand_offs.add(task)
        task.add_done_callback(hand_offs.discard)

    async def hand_off(after: SpeechHandle | None, retrying: bool) -> None:
        if after:
            await after.wait_for_playout()
        caller = session.room_io.linked_participant
        if watch.under_way or watch.ended or caller is None:
            return
        if DROP_TRANSFERS == "always" or (DROP_TRANSFERS == "once" and not retrying):
            logger.warning("Losing this transfer on purpose (DROP_TRANSFERS=%s)", DROP_TRANSFERS)
            return
        watch.started()
        if caller.kind != rtc.ParticipantKind.PARTICIPANT_KIND_SIP:
            session.say("This is where a phone call would be transferred.")
        elif not await transfer(ctx, caller):
            watch.failed()
            if not watch.ended:
                session.say(OFFER_CALLBACK)

    def retry() -> None:
        start_hand_off(session.say(RETRYING), retrying=True)

    def give_up() -> None:
        session.say(OFFER_CALLBACK)

    watch = TransferWatch(TRANSFER_TIMEOUT, retry, give_up)

    async def on_moment(moment: Moment) -> None:
        said_at = call.started_at + moment.at
        if time.time() - said_at > STALE_AFTER:
            return
        if moment.kind == "escalation_request":
            logger.info("The caller asked for a person")
            # In the background: a transfer takes as long as the phone rings, and the next moment
            # can't wait for that.
            start_hand_off(session.current_speech)
        elif moment.kind == "transfer_promised":
            watch.promised(said_at)

    call = SparkleCall("Harbor Bikes call", ["escalation_request", "transfer_promised"], on_moment)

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

    # Not every way of losing a caller closes the session.
    @ctx.room.on("participant_disconnected")
    def on_hang_up(_participant: rtc.RemoteParticipant) -> None:
        watch.call_ended()

    @session.on("close")
    def on_close(event: CloseEvent) -> None:
        watch.call_ended()
        # Without this, the job outlives the call until LiveKit closes the empty room.
        ctx.shutdown(event.reason.value)

    return call


async def transfer(ctx: JobContext, caller: rtc.RemoteParticipant) -> bool:
    """Transfers the caller to TRANSFER_TO, and reports whether the phone there was answered."""
    try:
        response = await ctx.api.sip.transfer_sip_participant(
            api.TransferSIPParticipantRequest(
                room_name=ctx.room.name,
                participant_identity=caller.identity,
                transfer_to=TRANSFER_TO,
            )
        )
    except (api.ServerError, aiohttp.ClientError, TimeoutError) as error:
        logger.warning("The transfer failed: %r", error)
        return False
    # LiveKit can answer without an error and still not have connected the call.
    return response.status == api.SIPTransferStatus.STS_TRANSFER_SUCCESSFUL


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    session: AgentSession[None] = AgentSession(
        stt=inference.STT("deepgram/nova-3", language="en"),
        llm=inference.LLM("openai/gpt-4.1-mini"),
        tts=inference.TTS("cartesia/sonic-3", voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"),
    )
    call = connect_sparkle(ctx, session)

    # Runs after the session has closed, so the last turn is already queued.
    ctx.add_shutdown_callback(call.end)

    await session.start(Agent(instructions=INSTRUCTIONS), room=ctx.room)
    session.generate_reply(instructions="Greet the caller and ask how you can help.")
