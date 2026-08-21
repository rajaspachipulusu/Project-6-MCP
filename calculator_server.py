from mcp.server import MCPServer


# Create an MCP server
mcp = MCPServer("Calculator Server")


# @mcp.tool()
# def add(a: int, b: int) -> int:
#     """Add two numbers together."""
#     return a + b

# @mcp.tool()
# def add(a: float, b: float) -> float:
#     """Add two numbers together."""
#     return a + b

@mcp.tool()
def add(a: int, b: int, round_result: bool = False) -> float:
    """Add two numbers together."""
    result = a + b

    if round_result:
        return round(result)

    return result

@mcp.tool()
def subtract(a: float, b: float) -> float:
    """Subtract b from a."""
    return a - b

@mcp.tool()
def multiply(a: float, b: float) -> float:
    """Multiply two numbers together."""
    return a * b

@mcp.resource("greeting://hello")
def greeting() -> str:
    """A simple greeting resource."""
    return "Hello from my MCP server!"

if __name__ == "__main__":
    mcp.run()