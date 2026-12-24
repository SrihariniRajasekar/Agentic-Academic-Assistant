"""MCP server with the academic tools. The API talks to it over stdio, and any
other MCP client can too:  python -m app.mcp_server
"""
import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from app import config, deadlines, rag
from app.db.postgres import SCHEMA, SessionLocal, compute_cgpa, run_select

mcp = FastMCP("academic-assistant-tools")


@mcp.tool()
def calc_cgpa() -> str:
    """Current credit-weighted CGPA across all graded courses."""
    with SessionLocal() as db:
        return f"Current CGPA: {compute_cgpa(db)}"


@mcp.tool(description=(
    "Run one read-only SQL SELECT on the student's academic database, for "
    "questions about courses, grades, credits or semesters. Tables: " + SCHEMA +
    ". Match course names case-insensitively with lower(title) LIKE."
))
def query_academic_db(sql: str) -> str:
    try:
        return json.dumps(run_select(sql), default=str)
    except Exception as e:  # returned so the model can correct its query
        return f"Query failed: {e}"


@mcp.tool()
def search_notes(query: str) -> str:
    """Search the student's course notes. Returns excerpts labelled with file and page."""
    return rag.search(query)


@mcp.tool()
def check_deadline(course_code: str | None = None, days: int = 14) -> str:
    """Upcoming assignment and exam deadlines in the next `days` days, or every
    deadline for one course code."""
    return deadlines.describe(course_code, days)


@mcp.tool()
def ingest_note(filename: str) -> str:
    """Index a file that is already in the notes folder."""
    path = config.NOTES_DIR / Path(filename).name
    if not path.is_file() or path.suffix.lower() not in config.NOTE_SUFFIXES:
        return "ERROR: file not found or unsupported type"
    try:
        return str(rag.ingest_file(path))
    except Exception as e:
        return f"ERROR: {e}"


if __name__ == "__main__":
    # Load the embedding model before serving: importing it lazily inside a
    # stdio server can hang on Windows.
    rag.get_vectorstore()
    mcp.run()
