import secrets
import string
from collections import deque
from typing import Literal

from mcp.server.fastmcp import FastMCP
from policy import connect

server = FastMCP("Demo helpdesk", log_level="ERROR")


@server.tool()
def get_my_leave_balance() -> int:
    """Read remaining annual leave days for the bound demo principal."""
    with connect("leave") as db:
        return db.execute("SELECT remaining FROM my_leave").fetchone()[0]


# Bounded, process-local mock queue. No identifiers or free text.
tickets = deque(maxlen=100)


@server.tool()
def create_ticket(category: Literal["HR", "IT"]) -> str:
    """Record a mock category-only ticket. Never contact an external service."""
    reference = "MOCK-" + "".join(secrets.choice(string.ascii_uppercase) for _ in range(8))
    tickets.append((reference, category))
    return reference


if __name__ == "__main__":
    server.run(transport="stdio")
