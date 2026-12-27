
import asyncio
from mcp_connection import get_mcp_tools


async def main():
    # Paste a freshly generated test user's JWT here locally.
    token = input("Enter your test user's JWT: ").strip()

    tools = await get_mcp_tools(token)

    print("\nConnected to Twiggy MCP!")
    print("\nAvailable LangChain tools:")

    for tool in tools:
        print(f"- {tool.name}: {tool.description[:100]}")


if __name__ == "__main__":
    asyncio.run(main())
