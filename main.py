"""
A weather app using the GitHub Copilot SDK
"""
import asyncio
import random
import sys

from typing import Optional
from pydantic import BaseModel, Field

from copilot import CopilotClient, CopilotSession, SessionConfig, SessionEvent
from copilot.generated.session_events import SessionEventType
from copilot.tools import define_tool

# gpt-4.1 is still accepted by the API at runtime. It is removed from the SessionConfig.model Literal[str] though
MODEL_NAME: str = "gpt-4.1"

class GetWeatherParams(BaseModel):
    city: str = Field(description = "The name of the city to get")

@define_tool(description="Get the current weather for a city")
async def get_weather(params: GetWeatherParams) -> dict[str, str]:
    city: str = params.city
    conditions: list[str] = ["sunny", "cloudy", "rainy", "partly cloudy"]
    temp: int = random.randint(-10, 40)
    condition: str = random.choice(conditions)
    return {"city": city, "temperature": f"{temp}°C", "condition": condition}

async def main() -> None:
    client: CopilotClient = CopilotClient()
    await client.start()

    session_config: SessionConfig = SessionConfig()
    session_config["model"] = MODEL_NAME # type: ignore
    session_config["streaming"] = True
    session_config["tools"] = [get_weather]

    session: CopilotSession = await client.create_session(session_config)

    def handle_event(event: SessionEvent) -> None:
        delta_content: Optional[str] = event.data.delta_content
        if event.type == SessionEventType.ASSISTANT_MESSAGE_DELTA and delta_content:
            sys.stdout.write(delta_content)
            sys.stdout.flush()
    
    session.on(handle_event)

    print("🌤️  Weather Assistant (type 'exit' to quit)")
    print("   Try: 'What's the weather in Paris?' or 'Compare weather in NYC and LA'\n")

    while True:
        try:
            user_input: str = input("You: ")
        except EOFError:
            break

        if user_input.lower() == "exit":
            break

        sys.stdout.write("Assistant: ")
        await session.send_and_wait({"prompt": user_input})
        print("\n")

    await client.stop()


if __name__ == "__main__":
    asyncio.run(main())
