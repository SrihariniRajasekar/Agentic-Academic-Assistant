"""Settings shared by the API, the MCP server and the scripts."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
# utf-8-sig: Windows editors often add a BOM that would hide the first variable.
load_dotenv(BACKEND_DIR / ".env", encoding="utf-8-sig")
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")


def _path(name: str, default: str) -> Path:
    """Relative paths are resolved from backend/, not from the current folder."""
    p = Path(os.getenv(name) or default)
    return p if p.is_absolute() else BACKEND_DIR / p


CHROMA_DIR = _path("CHROMA_PERSIST_DIR", "chroma_store")
DEADLINES_FILE = _path("DEADLINES_FILE", "data/deadlines.json")
NOTES_DIR = BACKEND_DIR / "data" / "notes"
NOTE_SUFFIXES = (".pdf", ".txt", ".md")
