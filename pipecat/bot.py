"""A phone support agent that offers a person when nobody on the call has the answer."""

import asyncio
import os
import time
from datetime import datetime
from typing import Any

from dotenv import load_dotenv
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.frames.frames import LLMRunFrame, TTSSpeakFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    AssistantTurnStoppedMessage,
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
    UserTurnStoppedMessage,
)
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.deepgram.tts import DeepgramTTSService
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.transports.base_transport import TransportParams
from pipecat.workers.runner import WorkerRunner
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


def connect_sparkle(worker: PipelineWorker, aggregators: LLMContextAggregatorPair) -> SparkleCall:
    """Sends what both sides say to Sparkle, and speaks the offer on the first knowledge gap."""
    offered = False
    caller_quiet = asyncio.Event()
    caller_quiet.set()

    async def offer_person(moment: Moment) -> None:
        nonlocal offered
        # Once per call: the offer is itself a turn, and must not lead to another offer.
        if not offered:
            offered = True
            await caller_quiet.wait()
            await worker.queue_frame(TTSSpeakFrame(OFFER))

    call = SparkleCall("Harbor Bikes call", ["knowledge_gap"], offer_person)

    @aggregators.user().event_handler("on_user_turn_started")
    async def on_user_turn_started(_aggregator: Any, _strategy: Any) -> None:
        caller_quiet.clear()

    @aggregators.user().event_handler("on_user_turn_stopped")
    async def on_user_turn_stopped(
        _aggregator: Any, _strategy: Any, message: UserTurnStoppedMessage
    ) -> None:
        caller_quiet.set()
        call.add_turn("caller", message.content or "", unix(message.timestamp), time.time())

    @aggregators.assistant().event_handler("on_assistant_turn_stopped")
    async def on_assistant_turn_stopped(
        _aggregator: Any, message: AssistantTurnStoppedMessage
    ) -> None:
        call.add_turn("agent", message.content, unix(message.timestamp), time.time())

    return call


def unix(timestamp: str) -> float:
    # Pipecat leaves it empty for words transcribed after their turn closed.
    return datetime.fromisoformat(timestamp).timestamp() if timestamp else time.time()


async def bot(runner_args: RunnerArguments) -> None:
    """Pipecat's runner calls this once per call."""
    transport = await create_transport(
        runner_args,
        {"webrtc": lambda: TransportParams(audio_in_enabled=True, audio_out_enabled=True)},
    )
    context = LLMContext()
    aggregators = LLMContextAggregatorPair(
        context, user_params=LLMUserAggregatorParams(vad_analyzer=SileroVADAnalyzer())
    )
    worker = PipelineWorker(
        Pipeline(
            [
                transport.input(),
                DeepgramSTTService(api_key=os.environ["DEEPGRAM_API_KEY"]),
                aggregators.user(),
                OpenAILLMService(
                    api_key=os.environ["OPENAI_API_KEY"],
                    settings=OpenAILLMService.Settings(system_instruction=INSTRUCTIONS),
                ),
                DeepgramTTSService(api_key=os.environ["DEEPGRAM_API_KEY"]),
                transport.output(),
                aggregators.assistant(),
            ]
        )
    )
    runner = WorkerRunner(handle_sigint=runner_args.handle_sigint)
    await runner.add_workers(worker)

    @transport.event_handler("on_client_connected")
    async def on_client_connected(_transport: Any, _client: Any) -> None:
        context.add_message({"role": "developer", "content": "Greet the caller."})
        await worker.queue_frame(LLMRunFrame())

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(_transport: Any, _client: Any) -> None:
        await runner.cancel()

    call = connect_sparkle(worker, aggregators)
    try:
        await runner.run()
    finally:
        await call.end()


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
