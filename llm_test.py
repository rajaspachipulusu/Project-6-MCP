# # from ollama import chat

# # response = chat(
# #     model="qwen3:8b",
# #     messages=[
# #         {
# #             "role": "user",
# #             "content": "What is 25 multiplied by 4?"
# #         }
# #     ]
# # )

# # print(response.message.content)

# import asyncio

# from ollama import chat
# from mcp import ClientSession, StdioServerParameters
# from mcp.client.stdio import stdio_client


# async def main():

#     server_params = StdioServerParameters(
#         command="python",
#         args=["server.py"],
#     )

#     async with stdio_client(server_params) as (read, write):

#         async with ClientSession(read, write) as session:

#             # Initialize MCP connection
#             await session.initialize()

#             # Discover MCP tools
#             tools_result = await session.list_tools()

#             print("MCP tools discovered:")

#             for tool in tools_result.tools:
#                 print(f"- {tool.name}")

#             ollama_tools = []

#             # Converting MCP tools to Ollama function format
#             for tool in tools_result.tools:
#                 ollama_tools.append(
#                     {
#                         "type": "function",
#                         "function": {
#                             "name": tool.name,
#                             "description": tool.description,
#                             "parameters": tool.input_schema,
#                         },
#                     }
#                 )

#             # Call Qwen
#             response = chat(
#                 model="qwen3:8b",
#                 messages=[
#                     {
#                         "role": "user",
#                         "content": "What is 25 minus 4?"
#                     }
#                 ],
#                 tools=ollama_tools
#             )

#             # if response.message.tool_calls:

#             #     tool_call = response.message.tool_calls[0]

#             #     tool_name = tool_call.function.name
#             #     tool_arguments = tool_call.function.arguments

#             #     print("\nLLM selected tool:")
#             #     print(tool_name)

#             #     print("\nLLM selected arguments:")
#             #     print(tool_arguments)

#             print("\nLLM response:")
#             print(response)
#             if response.message.tool_calls:

#                 tool_call = response.message.tool_calls[0]

#                 tool_name = tool_call.function.name
#                 tool_arguments = tool_call.function.arguments

#                 print("\nLLM selected tool:")
#                 print(tool_name)

#                 print("\nLLM selected arguments:")
#                 print(tool_arguments)

#                 # Execute the selected MCP tool
#                 result = await session.call_tool(
#                     tool_name,
#                     arguments=tool_arguments,
#                 )
#                 tool_result = result.structured_content

#                 print("\nStructured tool result:")
#                 print(tool_result)

#                 # print("\nMCP tool result:")
#                 # print(result)

#                 final_response = chat(
#                 model="qwen3:8b",
#                 messages=[
#                     {
#                         "role": "user",
#                         "content": "What is 25 minus 4?"
#                     },
#                     response.message,
#                     {
#                         "role": "tool",
#                         "content": str(tool_result),
#                     },
#                 ],
#                 tools=ollama_tools,
#             )

#             print("\nFinal answer:")
#             print(final_response.message.content)

# if __name__ == "__main__":
#     asyncio.run(main())



# Improved version.


import asyncio

from ollama import chat
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


MODEL_NAME = "qwen3:8b"

SYSTEM_PROMPT = """
You are an AI data assistant working with an MCP server.

You have access to tools that operate on an employee CSV dataset.

Rules:

1. Use MCP tools whenever the user's question requires information from the CSV.
2. Do not guess CSV column names.
3. If you need to know which columns exist, call get_columns().
4. Use the result of get_columns() to identify the correct column.
5. After identifying the correct column, call the appropriate CSV tool.
6. You may call multiple tools if necessary.
7. Use the result returned by the MCP server to answer the user.
8. Do not perform CSV calculations yourself when an MCP tool is available.
9. If a tool returns an error, explain the error clearly.
10. When you have enough information, provide a concise final answer.
"""


def convert_mcp_tools_to_ollama(tools_result):
    """
    Convert MCP tool definitions into the tool format
    expected by the Ollama chat API.

    MCP gives us:
        name
        description
        input_schema

    Ollama expects:
        type
        function
            name
            description
            parameters
    """

    ollama_tools = []

    for tool in tools_result.tools:
        ollama_tools.append(
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            }
        )

    return ollama_tools

async def process_question(
    session,
    question,
    ollama_tools,
    max_steps=5,
):
    """
    Run the LLM + MCP agent loop.

    The LLM can:
    1. Answer directly.
    2. Request an MCP tool.
    3. Receive the tool result.
    4. Request another tool.
    5. Eventually provide a final answer.

    max_steps prevents an infinite tool-calling loop.
    """

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": question,
        }
    ]

    for step in range(max_steps):

        print(f"\n--- Agent Step {step + 1} ---")

        response = chat(
            model=MODEL_NAME,
            messages=messages,
            tools=ollama_tools,
        )
        print("\nLLM response:")
        print(response)

        # -------------------------------------------------
        # Case 1: LLM wants to use a tool
        # -------------------------------------------------

        if response.message.tool_calls:

            # Add the assistant's tool-call message
            messages.append(
                {
                    "role": "assistant",
                    "content": response.message.content,
                    "tool_calls": response.message.tool_calls,
                }
            )

            # Execute every requested tool
            for tool_call in response.message.tool_calls:

                tool_name = tool_call.function.name
                tool_arguments = tool_call.function.arguments

                print(f"Tool selected: {tool_name}")
                print(f"Arguments: {tool_arguments}")

                result = await session.call_tool(
                    tool_name,
                    arguments=tool_arguments,
                )

                tool_result = result.structured_content

                print(f"Tool result: {tool_result}")

                # Add tool result back into conversation
                messages.append(
                    {
                        "role": "tool",
                        "content": str(tool_result),
                    }
                )

            # Continue the loop
            continue

        # -------------------------------------------------
        # Case 2: LLM has final answer
        # -------------------------------------------------

        return response.message.content

    return "I could not complete the request within the allowed number of steps."



def ask_llm(question, ollama_tools):
    """
    Send the user's question to Qwen.

    The MCP tools discovered from the server are also
    provided to Qwen so that it can decide whether
    a tool is required.
    """

    response = chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": question,
            }
        ],
        tools=ollama_tools,
    )

    return response


async def execute_mcp_tool(session, tool_call):
    """
    Execute the MCP tool selected by the LLM.

    The LLM provides:
        tool name
        tool arguments

    We pass those directly to the MCP server.
    """

    tool_name = tool_call.function.name
    tool_arguments = tool_call.function.arguments

    print("\nLLM selected tool:")
    print(tool_name)

    print("\nLLM selected arguments:")
    print(tool_arguments)

    result = await session.call_tool(
        tool_name,
        arguments=tool_arguments,
    )

    return result


def generate_final_answer(question, response, tool_result, ollama_tools):
    """
    Send the original question, the LLM's tool call,
    and the tool result back to Qwen.

    Qwen then converts the raw tool result into
    a natural-language answer.
    """

    final_response = chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": question,
            },
            {
                "role": "assistant",
                "content": response.message.content,
                "tool_calls": response.message.tool_calls,
            },
            {
                "role": "tool",
                "content": str(tool_result),
            },
        ],
        tools=ollama_tools,
    )

    return final_response


async def main():

    # MCP server configuration
    server_params = StdioServerParameters(
        command="python",
        args=["csv_server.py"],
    )

    # Start MCP server and establish connection
    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            # Initialize MCP connection
            await session.initialize()

            # Discover available MCP tools
            tools_result = await session.list_tools()

            print("\nMCP tools discovered:")

            for tool in tools_result.tools:
                print(f"- {tool.name}")

            # Convert MCP tools to Ollama format
            ollama_tools = convert_mcp_tools_to_ollama(
                tools_result
            )

            # # Interactive question loop
            # while True:

            #     print("\n" + "=" * 50)

            #     question = input(
            #         "Ask a question (or type 'exit' to quit): "
            #     )

            #     # Exit condition
            #     if question.lower() in ["exit", "quit"]:
            #         print("Goodbye!")
            #         break

            #     # Ignore empty questions
            #     if not question.strip():
            #         continue

            #     # Ask Qwen
            #     response = ask_llm(
            #         question,
            #         ollama_tools,
            #     )

            #     # Check whether Qwen selected a tool
            #     if response.message.tool_calls:

            #         tool_call = response.message.tool_calls[0]

            #         # Execute MCP tool
            #         result = await execute_mcp_tool(
            #             session,
            #             tool_call,
            #         )

            #         # Extract structured result
            #         tool_result = result.structured_content

            #         print("\nMCP tool result:")
            #         print(tool_result)

            #         # Ask Qwen to generate final answer
            #         final_response = generate_final_answer(
            #             question,
            #             response,
            #             tool_result,
            #             ollama_tools,
            #         )

            #         print("\nFinal answer:")
            #         print(
            #             final_response.message.content
            #         )

            #     else:

            #         # Qwen answered directly without a tool
            #         print("\nFinal answer:")
            #         print(response.message.content)
            while True:

                print("\n" + "=" * 50)

                question = input(
                    "Ask a question (or type 'exit' to quit): "
                )

                if question.lower() in ["exit", "quit"]:
                    print("Goodbye!")
                    break

                if not question.strip():
                    continue

                answer = await process_question(
                    session=session,
                    question=question,
                    ollama_tools=ollama_tools,
                    max_steps=5,
                )

                print("\nFinal answer:")
                print(answer)

if __name__ == "__main__":
    asyncio.run(main())