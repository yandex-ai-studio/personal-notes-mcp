# Personal Notes MCP Server

A minimal educational MCP server for storing and querying personal notes.

## Features

- In-memory notes storage (no persistence; data resets on restart)
- Notes grouped by `notebook` (for example: `diary`, `exercise`)
- Fields per note: `id`, `created_at`, `title`, `body`, `notebook`
- Default notebook: `scrapbook` (when not provided on insert)
- MCP tools:
  - `add_note`
  - `list_notes`
  - `list_recent_notes`
  - `search_notes`
  - `delete_note`
  - `move_note`

## Requirements

- Python 3.10+

## Install

```bash
pip install -e .
```

## Run (HTTP)

```bash
notes-mcp
```

Optional environment variables:

- `NOTES_HOST` (default: `0.0.0.0`)
- `NOTES_PORT` (default: `8000`)

## Tool I/O (JSON)

### `add_note`
Input fields:
- `title: string`
- `body: string`
- `notebook?: string` (optional, defaults to `scrapbook`)
- `created_at?: string` (optional, defaults to current UTC)

Output:
- inserted note object

### `list_notes`
Input fields:
- `notebook?: string`
- `limit?: int` (default `100`)

Output:
- `{ "notes": [...], "count": N }`

### `list_recent_notes`
Input fields:
- `n?: int` (default `10`)

Output:
- `{ "notes": [...], "count": N }`

### `search_notes`
Input fields:
- `query: string`
- `notebook?: string`
- `limit?: int` (default `100`)

Behavior:
- case-insensitive substring match in `title` or `body`

Output:
- `{ "notes": [...], "count": N }`

### `delete_note`
Input fields:
- `note_id: int`

Output:
- `{ "deleted": true/false, "note_id": id }`

### `move_note`
Input fields:
- `note_id: int`
- `to_notebook: string`

Output:
- updated note object

## Deploy notes

- FastMCP Cloud: deploy this repo and run `notes-mcp` as the startup command.
- VM: install dependencies and run `notes-mcp` behind your preferred process manager/reverse proxy.
