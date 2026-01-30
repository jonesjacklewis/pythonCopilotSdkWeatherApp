"""
A weather app using the GitHub Copilot SDK
"""
import asyncio

from typing import Optional

from copilot import CopilotClient, CopilotSession, SessionConfig, SessionEvent

async def main() -> None:
    client: CopilotClient = CopilotClient()
    await client.start()

    session_config: SessionConfig = SessionConfig()
    session_config["model"] = "claude-sonnet-4"

    session: CopilotSession = await client.create_session(session_config)
    response: Optional[SessionEvent] = await session.send_and_wait({"prompt": "What is 2 + 2?"})

    if response is None:
        return
    
    print(response.data.content)

    await client.stop()


if __name__ == "__main__":
    asyncio.run(main())
