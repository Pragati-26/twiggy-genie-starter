
import os

from dotenv import load_dotenv
from fastmcp import Client
from langchain.mcp import MCPAdapter

from pathlib import Path


# Load environment variables
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path)

MCP_URL = os.getenv("TWIGGY_MCP_URL")

if not MCP_URL:
    raise ValueError("TWIGGY_MCP_URL is missing from agent/.env")


async def get_mcp_tools(user_token: str):
    """
    Connect to Twiggy MCP server using the authenticated user's JWT.
    Return all available MCP tools adapted for LangChain.
    """

    if not user_token:
        raise ValueError("User authentication token is required.")

    # Create an MCP client with this user's Bearer JWT
    client = Client(
        MCP_URL,
        auth=user_token
    )

    # Adapt MCP tools for LangChain
    adapter = MCPAdapter(client)

    tools = await adapter.list_tools()

    return tools
