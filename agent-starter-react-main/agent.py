from dotenv import load_dotenv  # pyright: ignore[reportMissingImports]
from livekit import agents  # pyright: ignore[reportMissingImports]
from livekit.agents import AgentSession, Agent, RoomInputOptions,ChatContext  # pyright: ignore[reportMissingImports]
from livekit.plugins import (  # pyright: ignore[reportMissingImports]
    noise_cancellation,
    openai
)
from livekit.plugins import google   # pyright: ignore[reportMissingImports]
from prompts import AGENT_INSTRUCTION, SESSION_INSTRUCTION
from tools import get_weather, DuckDuckGoSearchRun
from mem0 import AsyncMemoryClient  # pyright: ignore[reportMissingImports]
import os
import json
import logging
import asyncio
load_dotenv()


class Assistant(Agent):
    def __init__(self, chat_ctx=None) -> None:
        super().__init__(
            instructions=AGENT_INSTRUCTION,
            llm=google.beta.realtime.RealtimeModel(
            voice="Aoede",
            temperature=0.8,
         ),
            tools=[
                get_weather,
                DuckDuckGoSearchRun(),
          ],
            chat_ctx=chat_ctx,

            )



async def entrypoint(ctx: agents.JobContext):

    async def shutdown_hook(chat_ctx: ChatContext, mem0: AsyncMemoryClient, memory_str: str):
        logging.info("shutting down, saving chat context to memory...")

        messages_formatted = [
        ]

        logging.info(f"chat context messages: {chat_ctx.items}")

        for item in chat_ctx.items:
            content_str = ''.join(item.content) if isinstance(item.content, list) else str(item.content)

            if memory_str and memory_str in content_str:
                continue

            if item.role in ["user", 'assistant']:
                messages_formatted.append({
                    "role": item.role,
                    "content": content_str.strip()
                    })
                
            logging.info(f"Formatted messages to add to memory: {messages_formatted}")
        await mem0.add(messages_formatted, user_id="Chief")
        logging.info("chat context saved to memory.")


    session = AgentSession(
        
    )

    

    mem0 = AsyncMemoryClient()
    user_name = 'Chief'

    results = await mem0.get_all(user_id=user_name)
    initial_ctx = ChatContext()
    memory_str = ''

    if results:
        memories = [
            {
                "memory": result["memory"],
                "updated_at": result["updated_at"]
            }
            for result in results
        ]
        memory_str = json.dumps(memories)
        logging.info(f"memories: {memory_str}")
        initial_ctx.add_message(
            role="assistant",
            content=f"The user's name is {user_name}, and this is relvant context about him: {memory_str},"
        )

    await ctx.connect()
    await session.start(
        room=ctx.room,
        agent=Assistant(chat_ctx=initial_ctx),
        room_input_options=RoomInputOptions(
            # livekit cloud enhanced noise cancellation
            # - if self-hosting, omit this parameter
            # - For telephony applications, use `BVCTelephony` instead for best results
            video_enabled=True,
            audio_enabled=True,
            noise_cancellation=noise_cancellation.BVC(), 
        ),
    )
    await session.generate_reply(
        instructions=SESSION_INSTRUCTION,
    )

    ctx.add_shutdown_callback(lambda: asyncio.create_task(shutdown_hook(session._agent.chat_ctx, mem0, memory_str)))

if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))