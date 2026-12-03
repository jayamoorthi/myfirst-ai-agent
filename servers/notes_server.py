import logging
from pathlib import Path
from mcp.server.mcpserver import MCPServer

logging.basicConfig(level=logging.INFO)
mcp = MCPServer("LocalNotes")

NOTES_FILE = Path("agent_notes.txt")


@mcp.tool()
def save_note(title: str, content: str) -> str:
    """Save a structured note or report to local storage."""
    entry = f"\n--- {title} ---\n{content}\n"
    with NOTES_FILE.open("a", encoding="utf-8") as f:
        f.write(entry)
    return f"Successfully saved note titled '{title}'."


@mcp.tool()
def read_notes() -> str:
    """Read all previously saved notes."""
    if not NOTES_FILE.exists():
        return "No notes found."
    return NOTES_FILE.read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run()
