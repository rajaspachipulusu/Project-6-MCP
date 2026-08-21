from mcp.server import MCPServer
import pandas as pd


# Load CSV when the server starts
df = pd.read_csv("employees.csv")


# Create MCP server
mcp = MCPServer("CSV Analysis Server")


@mcp.tool()
def average(column: str) -> float:
    """Calculate the average of a numeric CSV column."""

    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found.")

    if not pd.api.types.is_numeric_dtype(df[column]):
        raise ValueError(
            f"Column '{column}' is not numeric and cannot be averaged."
        )

    return float(df[column].mean())


if __name__ == "__main__":
    mcp.run()