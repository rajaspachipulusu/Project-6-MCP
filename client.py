import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():

    server_params = StdioServerParameters(
        command="python",
        args=["server.py"],
    )

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            # Initialize the MCP connection
            await session.initialize()

            # Discover available tools
            tools = await session.list_tools()

            # print("Available tools:")

            # for tool in tools.tools:
            #     print(f"- {tool.name}: {tool.description}")

            print("Available tools:")

            for tool in tools.tools:
                print(f"\nTool name: {tool.name}")
                print(f"Description: {tool.description}")
                print(f"Input schema: {tool.input_schema}")

            # Discover available resources
            resources = await session.list_resources()

            print("\nAvailable resources:")

            for resource in resources.resources:
                print(f"- {resource.uri}: {resource.name}")

            # Call the add tool
            result = await session.call_tool(
                "add",
                arguments={
                    "a": 2,
                    "b": 3,
                },
            )

            print("\nTool result:")
            print(result)

            resource_result = await session.read_resource(
                "greeting://hello"
            )

            print("\nResource content:")
            print(resource_result)

            
if __name__ == "__main__":
    asyncio.run(main())