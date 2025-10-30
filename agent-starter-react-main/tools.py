import logging
from livekit.agents import function_tool, RunContext
import requests
from langchain_community.tools import DuckDuckGoSearchRun
import os
import smtplib
from email.mime.multipart import MIMEMultipart  
from email.mime.text import MIMEText
from typing import Optional

@function_tool()
async def get_weather(
        context: RunContext, # type: ignore
        city: str) -> str:
    """
    Get the current weather for a given city.
    """
    try:
        response = requests.get(
            f"http://wttr.in/{city}?format=3")
        if response.status_code == 200:
            logging.info(f"Weather in {city}: {response.text.strip()}")
            return response.text.strip()
        else:
            logging.error(f"Error fetching weather for {city}: {response.status_code}")
            return f"could not retrieve weather for {city}."
    except Exception as e:
        logging.error(f"Error retrieving weather for {city}: {e}")
        return f"An error occurred while fetching the weather for {city}."

@function_tool()
async def search_web(
        context: RunContext,  # type: ignore
        query: str,
        num_results: int = 3
    ) -> str:
    """
    Perform a web search using DuckDuckGo and return the top results.
    """
    try:
        results = DuckDuckGoSearchRun().run(tool_input=query)
        logging.info(f"Web search results for '{query}': {results}")
        return results
    except Exception as e:
        logging.error(f"Error performing web search for '{query}': {e}")
        return f"An error occurred while performing the web search for '{query}'."