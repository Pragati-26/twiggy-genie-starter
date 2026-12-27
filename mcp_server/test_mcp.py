
import asyncio
import os
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main():
    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        print("Please set TWIGGY_TEST_TOKEN first.")
        return

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx.AsyncClient(
        headers=headers,
        timeout=30
    ) as http_client:

        async with streamable_http_client(
            "http://127.0.0.1:8001/mcp",
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                print("\nConnected to Twiggy Genie MCP!")

                result = await session.list_tools()

                print("\nAvailable tools:")
                for tool in result.tools:
                    print("-", tool.name)

                print("\nTesting restaurant search...")

                response = await session.call_tool(
                    "search_restaurants",
                    {
                        "veg_only": True,
                        "max_distance_km": 15
                    }
                )

                for item in response.content:
                    if hasattr(item, "text"):
                        print(item.text)

                print("\nTesting menu retrieval...")

                menu_response = await session.call_tool(
                    "get_menu",
                    {
                        "restaurant_id": "R068"
                    }
                )

                for item in menu_response.content:
                    if hasattr(item, "text"):
                        print(item.text)


if __name__ == "__main__":
    asyncio.run(main())
