"""
A weather app using the GitHub Copilot SDK
"""
import asyncio
import sys

from typing import Optional

from copilot import CopilotClient, CopilotSession, MessageOptions, SessionConfig, SessionEvent
from copilot.generated.session_events import SessionEventType

# gpt-4.1 is still accepted by the API at runtime. It is removed from the SessionConfig.model Literal[str] though
MODEL_NAME: str = "gpt-4.1"

async def main() -> None:
    client: CopilotClient = CopilotClient()
    await client.start()

    session_config: SessionConfig = SessionConfig()
    session_config["model"] = MODEL_NAME # type: ignore
    session_config["streaming"] = True

    session: CopilotSession = await client.create_session(session_config)

    def handle_event(event: SessionEvent) -> None:
        delta_content: Optional[str] = event.data.delta_content
        if event.type == SessionEventType.ASSISTANT_MESSAGE_DELTA and delta_content:
            sys.stdout.write(delta_content)
            sys.stdout.flush()
        elif event.type == SessionEventType.SESSION_IDLE:
            print()
    
    session.on(handle_event)

    message_options: MessageOptions = MessageOptions(prompt = "Tell me a short joke")

    await session.send_and_wait(message_options)
    
    await client.stop()


if __name__ == "__main__":
    asyncio.run(main())
