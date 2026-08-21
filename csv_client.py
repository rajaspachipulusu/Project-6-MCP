import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():

    server_params = StdioServerParameters(
        command="python",
        args=["csv_server.py"],
    )

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            tools = await session.list_tools()

            print("Available tools:")

            for tool in tools.tools:
                print(f"- {tool.name}: {tool.description}")

            column = input("\nEnter column to average: ")

            result = await session.call_tool(
                "average",
                arguments={
                    "column": column
                },
            )
            

            print("\nTool result:")
            print(result)


if __name__ == "__main__":
    asyncio.run(main())