#
# Copyright (c) 2025, Daily
#
# SPDX-License-Identifier: BSD 2-Clause License
#

import os
import asyncio
import aiohttp

from dotenv import load_dotenv
from loguru import logger
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
)
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.services.groq.llm import GroqLLMService
from pipecat.services.plivo.tts import PlivoTTSService
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.transports.base_transport import BaseTransport
from pipecat.workers.runner import WorkerRunner
from pipecat.transcriptions.language import Language #for adding other languages
from pipecat.adapters.schemas.function_schema import FunctionSchema #for call handoff
from pipecat.services.llm_service import FunctionCallParams #also for call handoff
from pipecat.frames.frames import EndFrame, FunctionCallResultProperties, TTSSpeakFrame 
from pipecat.runner.utils import parse_telephony_websocket
from pipecat.serializers.plivo import PlivoFrameSerializer
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport

load_dotenv(override=True)

async def transfer_call(call_id: str, path: str = "/human"):
    """Plivo Transfer API: move the live A-leg to the XML at /human."""
    auth_id = os.getenv("PLIVO_AUTH_ID")
    auth_token = os.getenv("PLIVO_AUTH_TOKEN")
    url = f"https://api.plivo.com/v1/Account/{auth_id}/Call/{call_id}/"
    data = {
        "legs": "aleg",
        "aleg_url": f"{os.getenv('PUBLIC_URL')}{path}",
        "aleg_method": "POST",
    }
    logger.info(f">>> Sending Transfer API with aleg_url = {data['aleg_url']}")
    async with aiohttp.ClientSession() as session:
        
        async with session.post(url, json=data, auth=aiohttp.BasicAuth(auth_id, auth_token)) as resp:
            logger.info(f">>> Transfer API response: {resp.status} {await resp.text()}")
            

async def add_human_to_mpc(room: str):
    """MPC API: dial the human and add them to the room as an agent."""
    auth_id = os.getenv("PLIVO_AUTH_ID")
    auth_token = os.getenv("PLIVO_AUTH_TOKEN")
    url = f"https://api.plivo.com/v1/Account/{auth_id}/MultiPartyCall/name_{room}/Participant/"
    data = {
        "role": "agent",
        "from": os.getenv("PLIVO_PHONE_NUMBER"),
        "to": os.getenv("HUMAN_NUMBER"),
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data, auth=aiohttp.BasicAuth(auth_id, auth_token)) as resp:
            logger.info(f">>> MPC add participant response: {resp.status} {await resp.text()}")


async def run_bot(transport: BaseTransport, handle_sigint: bool, call_id: str):
    bot_language = os.getenv("BOT_LANGUAGE", "en")

    if bot_language == "te":
        instruction = (
            "You are a friendly assistant on a phone call. "
            "Always reply only in Telugu, written in Telugu script. "
            "Keep replies short and conversational. Avoid special characters or formatting. "
            "Begin by saying: 'నమస్కారం! ఇది ప్లివో చాట్‌బాట్ డెమో నుండి వచ్చిన ఆటోమేటెడ్ కాల్.'"
        )
        stt_settings = DeepgramSTTService.Settings(language=Language.TE)
        tts_settings = PlivoTTSService.Settings(
            voice="v2jq1LG20JPbAVrlTWmZ",  # Abhiram, Telugu
            language=Language.TE,
        )
    else:
        instruction = (
            "You are a friendly assistant. "
            "Your responses will be read aloud, so keep them concise and conversational. "
            "Avoid special characters or formatting. "
            "Begin by saying: 'Hello! This is an automated call from our Plivo chatbot demo.' "
        )
        stt_settings = None
        tts_settings = None
    
    instruction += (
        " Only if the caller clearly and explicitly asks to speak to a human, a person, "
        "an agent or a representative, call the transfer_to_human function. "
        "Never call it for greetings like hello, or for any other question. "
        "Otherwise, just keep talking with the caller normally."
    )

    llm = GroqLLMService(
        api_key=os.getenv("GROQ_API_KEY"),
        settings=GroqLLMService.Settings(system_instruction=instruction),
    )

    stt = DeepgramSTTService(
        api_key=os.getenv("DEEPGRAM_API_KEY"),
        settings=stt_settings,
    )

    tts = PlivoTTSService(
        auth_id=os.getenv("PLIVO_AUTH_ID"),
        auth_token=os.getenv("PLIVO_AUTH_TOKEN"),
        settings=tts_settings,
    )   

    async def transfer_to_human(params: FunctionCallParams):
        # Find what the caller actually said last
        last_user = ""
        for m in reversed(params.context.get_messages()):
            if m.get("role") == "user":
                last_user = str(m.get("content", ""))
                break
        logger.info(f">>> LLM wants handoff. Caller's last words: {last_user!r}")

        # Safety check: only hand off if the caller really asked for a person
        human_words = ["human", "person", "agent", "representative", "someone real",
                       "మనిషి", "ఏజెంట్", "వ్యక్తి"]
        if not any(w in last_user.lower() for w in human_words):
            logger.info(">>> Handoff blocked: caller did not ask for a person")
            await params.result_callback(
                {"status": "not transferred - the caller did not ask for a human. Continue the conversation."}
            )
            return

        logger.info(">>> HANDOFF REQUESTED by caller")
        await params.result_callback(
            {"status": "transferring"},
            properties=FunctionCallResultProperties(run_llm=False),
        )
        await params.llm.push_frame(
            TTSSpeakFrame("Sure, connecting you to a person now. Please hold.")
        )

        method = os.getenv("HANDOFF_METHOD", "dial")
        if method == "dial":
            logger.info(">>> HANDOFF via new Dial: ending the stream so Plivo runs the Dial")
            await worker.queue_frame(EndFrame())
        elif method == "transfer":
            await asyncio.sleep(4)  # let "connecting you" finish playing
            logger.info(f">>> HANDOFF via Transfer API for call {call_id}")
            await transfer_call(call_id)
            logger.info(">>> Ending the stream so Plivo runs the transferred XML")
            await worker.queue_frame(EndFrame())
        elif method == "mpc":
            await asyncio.sleep(4)  # let "connecting you" finish playing
            room = f"handoff-{call_id}"
            logger.info(f">>> HANDOFF via MultiPartyCall, room {room}")
            await transfer_call(call_id, f"/mpc?room={room}")
            await add_human_to_mpc(room)
            logger.info(">>> Human added; ending the stream so the customer enters the room")
            await worker.queue_frame(EndFrame())
            
            
    transfer_tool = FunctionSchema(
        name="transfer_to_human",
        description=(
            "Transfer the call to a human agent. Only use this when the caller's latest "
            "message explicitly asks to talk to a person, human, agent or representative. "
            "Do not use it for greetings or normal questions."
        ),
        properties={},
        required=[],
        handler=transfer_to_human,
    )

    context = LLMContext(tools=[transfer_tool])
    user_aggregator, assistant_aggregator = LLMContextAggregatorPair(context)

    pipeline = Pipeline(
        [
            transport.input(),  # Websocket input from client
            stt,  # Speech-To-Text
            user_aggregator,
            llm,  # LLM
            tts,  # Text-To-Speech
            transport.output(),  # Websocket output to client
            assistant_aggregator,
        ]
    )

    worker = PipelineWorker(
        pipeline,
        params=PipelineParams(
            audio_in_sample_rate=8000,
            audio_out_sample_rate=8000,
        ),
    )

    runner = WorkerRunner(handle_sigint=handle_sigint)
    await runner.add_workers(worker)

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        # Kick off the outbound conversation, waiting for the user to speak first
        logger.info("Starting outbound call conversation")

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("Outbound call ended")
        await runner.cancel()

    await runner.run()


async def bot(runner_args: RunnerArguments):
    """Main bot entry point."""
    transport_type, call_data = await parse_telephony_websocket(runner_args.websocket)
    logger.info(f"Call ID: {call_data['call_id']}  Stream ID: {call_data['stream_id']}")

    serializer = PlivoFrameSerializer(
        stream_id=call_data["stream_id"],
        call_id=call_data["call_id"],
        auth_id=os.getenv("PLIVO_AUTH_ID"),
        auth_token=os.getenv("PLIVO_AUTH_TOKEN"),
        params=PlivoFrameSerializer.InputParams(auto_hang_up=False),
    )

    transport = FastAPIWebsocketTransport(
        websocket=runner_args.websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            add_wav_header=False,
            serializer=serializer,
        ),
    )

    await run_bot(transport, runner_args.handle_sigint, call_data["call_id"])


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
