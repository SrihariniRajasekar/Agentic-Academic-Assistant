"""Run from backend/:  python check_setup.py
Checks Python, packages, keys and connections. Never prints secret values.
"""
import importlib
import os
import sys

failed = False


def check(label, fn):
    global failed
    try:
        fn()
        print(f"[OK]   {label}")
    except Exception as e:
        failed = True
        print(f"[FAIL] {label}: {type(e).__name__}: {str(e)[:200]}")


def python_version():
    assert sys.version_info[:2] in ((3, 11), (3, 12)), \
        f"found {sys.version.split()[0]}, use Python 3.12"


def packages():
    for name in ["fastapi", "uvicorn", "multipart", "sse_starlette", "langchain_groq",
                 "langchain_huggingface", "langchain_chroma", "sentence_transformers",
                 "langgraph", "chromadb", "sqlalchemy", "psycopg2", "pymongo", "mcp", "pypdf"]:
        importlib.import_module(name)


check("Python version", python_version)
check("Packages installed", packages)

from app import config  # noqa: E402  (loads .env)


def groq_key():
    assert os.getenv("GROQ_API_KEY"), "GROQ_API_KEY is missing from backend/.env"


def groq_call():
    from app.llm import get_chat_model
    get_chat_model().invoke("Say OK")


def database():
    from sqlalchemy import text
    from app.db.postgres import engine
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))


def mongodb():
    from app.db.mongo import get_db
    get_db().command("ping")


check("GROQ_API_KEY set", groq_key)
check("Groq model replies", groq_call)
check("Database " + ("(Postgres)" if os.getenv("DATABASE_URL") else "(local SQLite)"), database)
check("MongoDB", mongodb)
print("\nFix the FAIL lines above." if failed else "\nAll good.")
