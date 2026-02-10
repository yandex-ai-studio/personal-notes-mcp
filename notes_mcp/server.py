from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastmcp import FastMCP


mcp = FastMCP("Personal Notes MCP")


def _db_path() -> Path:
    return Path(os.getenv("NOTES_DB_PATH", "./data/notes.db"))


def _connect() -> sqlite3.Connection:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                notebook TEXT NOT NULL,
                created_at TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_notebook ON notes(notebook)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_notes_created_at ON notes(created_at DESC)"
        )


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clean_required(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be empty")
    return cleaned


def _validate_positive_int(value: int, field_name: str) -> int:
    if value <= 0:
        raise ValueError(f"{field_name} must be a positive integer")
    return value


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "notebook": row["notebook"],
        "created_at": row["created_at"],
        "title": row["title"],
        "body": row["body"],
    }


def _add_note(notebook: str, title: str, body: str, created_at: str | None = None) -> dict[str, Any]:
    notebook = _clean_required(notebook, "notebook")
    title = _clean_required(title, "title")
    body = _clean_required(body, "body")
    created_at = created_at.strip() if created_at else _utc_now_iso()

    with _connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO notes (notebook, created_at, title, body)
            VALUES (?, ?, ?, ?)
            """,
            (notebook, created_at, title, body),
        )
        note_id = int(cursor.lastrowid)
        row = conn.execute(
            "SELECT id, notebook, created_at, title, body FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()

    if row is None:
        raise RuntimeError("Failed to load inserted note")
    return _row_to_dict(row)


def _list_notes(notebook: str | None = None, limit: int = 100) -> dict[str, Any]:
    limit = _validate_positive_int(limit, "limit")

    with _connect() as conn:
        if notebook and notebook.strip():
            rows = conn.execute(
                """
                SELECT id, notebook, created_at, title, body
                FROM notes
                WHERE notebook = ?
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (notebook.strip(), limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, notebook, created_at, title, body
                FROM notes
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

    notes = [_row_to_dict(row) for row in rows]
    return {"notes": notes, "count": len(notes)}


def _list_recent_notes(n: int = 10) -> dict[str, Any]:
    return _list_notes(notebook=None, limit=_validate_positive_int(n, "n"))


def _search_notes(query: str, notebook: str | None = None, limit: int = 100) -> dict[str, Any]:
    query = _clean_required(query, "query")
    limit = _validate_positive_int(limit, "limit")
    like = f"%{query.lower()}%"

    with _connect() as conn:
        if notebook and notebook.strip():
            rows = conn.execute(
                """
                SELECT id, notebook, created_at, title, body
                FROM notes
                WHERE notebook = ?
                  AND (
                    LOWER(title) LIKE ?
                    OR LOWER(body) LIKE ?
                  )
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (notebook.strip(), like, like, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, notebook, created_at, title, body
                FROM notes
                WHERE LOWER(title) LIKE ?
                   OR LOWER(body) LIKE ?
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (like, like, limit),
            ).fetchall()

    notes = [_row_to_dict(row) for row in rows]
    return {"notes": notes, "count": len(notes)}


def _delete_note(note_id: int) -> dict[str, Any]:
    _validate_positive_int(note_id, "note_id")

    with _connect() as conn:
        cursor = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        deleted = cursor.rowcount > 0

    return {"deleted": deleted, "note_id": note_id}


init_db()


@mcp.tool(description="Add a note to a notebook")
def add_note(notebook: str, title: str, body: str, created_at: str | None = None) -> dict:
    return _add_note(notebook=notebook, title=title, body=body, created_at=created_at)


@mcp.tool(description="List notes in a notebook, or all notebooks")
def list_notes(notebook: str | None = None, limit: int = 100) -> dict:
    return _list_notes(notebook=notebook, limit=limit)


@mcp.tool(description="Get the latest n notes across all notebooks")
def list_recent_notes(n: int = 10) -> dict:
    return _list_recent_notes(n=n)


@mcp.tool(description="Search notes by case-insensitive text match in title/body")
def search_notes(query: str, notebook: str | None = None, limit: int = 100) -> dict:
    return _search_notes(query=query, notebook=notebook, limit=limit)


@mcp.tool(description="Delete a note by note_id")
def delete_note(note_id: int) -> dict:
    return _delete_note(note_id=note_id)


def main() -> None:
    host = os.getenv("NOTES_HOST", "0.0.0.0")
    port = int(os.getenv("NOTES_PORT", "8000"))
    mcp.run(transport="streamable-http", host=host, port=port)


if __name__ == "__main__":
    main()
