"""
A weather app using the GitHub Copilot SDK
"""
import asyncio
import logging
import sys

from typing import cast, Optional
from pydantic import BaseModel, Field

import httpx

from copilot import CopilotClient, CopilotSession, SessionConfig, SessionEvent
from copilot.generated.session_events import SessionEventType
from copilot.tools import define_tool

# gpt-4.1 is still accepted by the API at runtime. It is removed from the SessionConfig.model Literal[str] though
MODEL_NAME: str = "gpt-4.1"


class WeatherInformation(BaseModel):
    city_name: str = Field(description="The name of the city")
    city_latitude: float = Field(description="The latitude of the city")
    city_longitude: float = Field(description="The longitude of the city")
    temperature: float = Field(description="The current temperature in the city")
    temperature_unit: str = Field(description="The unit of the temperature (e.g., Celsius, Fahrenheit)")
    wind_speed: float = Field(description="The current wind speed in the city")
    wind_speed_unit: str = Field(description="The unit of the wind speed (e.g., m/s, km/h)")


class GetWeatherParams(BaseModel):
    latitude: float = Field(
        description="The latitude of the city to get the weather for")
    longitude: float = Field(
        description="The longitude of the city to get the weather for")
    name: str = Field(
        description="The name of the city to get the weather for")

@define_tool(description="Get the current weather for a city")
async def get_weather(params: GetWeatherParams) -> WeatherInformation:
    logging.info(f"TOOL get_weather called with: {params.model_dump()}")
    endpoint: str = f"https://api.open-meteo.com/v1/forecast?latitude={params.latitude}&longitude={params.longitude}&models=ukmo_seamless&current=temperature_2m,wind_speed_10m,rain,showers,snowfall,wind_direction_10m,apparent_temperature,relative_humidity_2m&wind_speed_unit=ms"

    async with httpx.AsyncClient() as client:
        r: httpx.Response = await client.get(endpoint)
    
        json_content = r.json()

        if "current_units" not in json_content:
            logging.error(f"current_units missing from weather API response: {json_content}")
            raise ValueError(
                f"Could not get weather for {params.name} at ({params.latitude}, {params.longitude})")

        current_units = json_content["current_units"]

        if not isinstance(current_units, dict):
            logging.error(f"current_units is not a dict in weather API response: {json_content}")
            raise ValueError(
                f"Could not get weather for {params.name} at ({params.latitude}, {params.longitude})")

        current_units = cast(dict[str, str], current_units)

        temperature_unit: str = current_units.get(
            "temperature_2m", "unknown unit")
        wind_speed_unit: str = current_units.get(
            "wind_speed_10m", "unknown unit")

        if "current" not in json_content:
            logging.error(f"current missing from weather API response: {json_content}")
            raise ValueError(
                f"Could not get weather for {params.name} at ({params.latitude}, {params.longitude})")

        current = cast(dict[str, str], json_content["current"])

        temperature_str: str = str(current.get("temperature_2m", "nan"))
        wind_speed_str: str = str(current.get("wind_speed_10m", "nan"))

        if temperature_str == "nan" or wind_speed_str == "nan":
            logging.error(f"Could not find temperature or wind speed in weather API response: {json_content}")
            raise ValueError(
                f"Could not get weather for {params.name} at ({params.latitude}, {params.longitude})")

        temperature: float = 0.0
        wind_speed: float = 0.0

        try:
            temperature = float(temperature_str)
            wind_speed = float(wind_speed_str)
        except ValueError:
            logging.error(f"Invalid temperature or wind speed values in weather API response: {json_content}")
            raise ValueError(
                f"Could not get weather for {params.name} at ({params.latitude}, {params.longitude})")

        return WeatherInformation(
            city_name=params.name,
            city_latitude=params.latitude,
            city_longitude=params.longitude,
            temperature=temperature,
            temperature_unit=temperature_unit,
            wind_speed=wind_speed,
            wind_speed_unit=wind_speed_unit
        )


async def main() -> None:
    
    # set logging to info and to log to a file
    logging.basicConfig(level=logging.INFO,
                        filename="copilot_weather_app.log",
                        filemode="a",
                        format="%(asctime)s - %(levelname)s - %(message)s")

    client: CopilotClient = CopilotClient()
    await client.start()

    session_config: SessionConfig = SessionConfig()
    session_config["model"] = MODEL_NAME  # type: ignore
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
