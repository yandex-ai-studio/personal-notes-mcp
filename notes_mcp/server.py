from __future__ import annotations

import os
from datetime import datetime, timezone

from fastmcp import FastMCP

mcp = FastMCP("Personal Notes MCP")

NOTES_BY_ID: dict[int, dict] = {}
NEXT_ID = 1


@mcp.tool(description="Add a note to a notebook")
def add_note(
    title: str,
    body: str,
    notebook: str | None = None,
    created_at: str | None = None,
) -> dict:
    global NEXT_ID

    title = title.strip()
    body = body.strip()
    notebook = (notebook or "").strip() or "scrapbook"
    created_at = (created_at or "").strip() or datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    if not title:
        raise ValueError("title must not be empty")
    if not body:
        raise ValueError("body must not be empty")

    note = {
        "id": NEXT_ID,
        "notebook": notebook,
        "created_at": created_at,
        "title": title,
        "body": body,
    }
    NOTES_BY_ID[NEXT_ID] = note
    NEXT_ID += 1
    return note


@mcp.tool(description="List notes in a notebook, or all notebooks")
def list_notes(notebook: str | None = None, limit: int = 100) -> dict:
    if limit <= 0:
        raise ValueError("limit must be a positive integer")

    notebook_filter = (notebook or "").strip()
    notes = list(NOTES_BY_ID.values())
    if notebook_filter:
        notes = [note for note in notes if note["notebook"] == notebook_filter]

    notes.sort(key=lambda n: (n["created_at"], n["id"]), reverse=True)
    notes = notes[:limit]
    return {"notes": notes, "count": len(notes)}


@mcp.tool(description="Get the latest n notes across all notebooks")
def list_recent_notes(n: int = 10) -> dict:
    if n <= 0:
        raise ValueError("n must be a positive integer")

    notes = list(NOTES_BY_ID.values())
    notes.sort(key=lambda n_: (n_["created_at"], n_["id"]), reverse=True)
    notes = notes[:n]
    return {"notes": notes, "count": len(notes)}


@mcp.tool(description="Search notes by case-insensitive text match in title/body")
def search_notes(query: str, notebook: str | None = None, limit: int = 100) -> dict:
    query = query.strip()
    if not query:
        raise ValueError("query must not be empty")
    if limit <= 0:
        raise ValueError("limit must be a positive integer")

    query_lower = query.lower()
    notebook_filter = (notebook or "").strip()

    notes = list(NOTES_BY_ID.values())
    if notebook_filter:
        notes = [note for note in notes if note["notebook"] == notebook_filter]

    notes = [
        note
        for note in notes
        if query_lower in note["title"].lower() or query_lower in note["body"].lower()
    ]
    notes.sort(key=lambda n: (n["created_at"], n["id"]), reverse=True)
    notes = notes[:limit]
    return {"notes": notes, "count": len(notes)}


@mcp.tool(description="Delete a note by note_id")
def delete_note(note_id: int) -> dict:
    if note_id <= 0:
        raise ValueError("note_id must be a positive integer")

    deleted = NOTES_BY_ID.pop(note_id, None) is not None
    return {"deleted": deleted, "note_id": note_id}


@mcp.tool(description="Move a note to another notebook")
def move_note(note_id: int, to_notebook: str) -> dict:
    if note_id <= 0:
        raise ValueError("note_id must be a positive integer")

    to_notebook = to_notebook.strip()
    if not to_notebook:
        raise ValueError("to_notebook must not be empty")

    note = NOTES_BY_ID.get(note_id)
    if note is None:
        raise ValueError(f"note with id={note_id} not found")

    note["notebook"] = to_notebook
    return note


def main() -> None:
    host = os.getenv("NOTES_HOST", "0.0.0.0")
    port = int(os.getenv("NOTES_PORT", "8000"))
    mcp.run(transport="streamable-http", host=host, port=port)


if __name__ == "__main__":
    main()
