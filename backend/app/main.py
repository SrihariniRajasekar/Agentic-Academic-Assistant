"""FastAPI backend.  Run from backend/:  uvicorn app.main:app --port 8000"""
import asyncio
import hmac
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from app import config, deadlines
from app.agents.graph import TOOL_LABELS, build_graph
from app.db import mongo
from app.db.postgres import Course, SessionLocal, compute_cgpa
from app.llm import get_chat_model
from app.mcp_client import call_text, mcp_session

MAX_UPLOAD = 10 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp_session() as session:
        async def call_tool(name, args):
            return await call_text(session, name, args)

        tools = (await session.list_tools()).tools
        app.state.graph = build_graph(get_chat_model(), tools, call_tool)
        app.state.call_tool = call_tool
        yield


app = FastAPI(title="Agentic Academic Assistant", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip().rstrip("/") for o in os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


def require_password(x_app_password: str = Header(default="")):
    """Single shared password. Off when APP_PASSWORD is not set."""
    expected = os.getenv("APP_PASSWORD")
    if expected and not hmac.compare_digest(x_app_password.encode(), expected.encode()):
        raise HTTPException(401, "Wrong or missing password")


protected = [Depends(require_password)]


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class Deadline(BaseModel):
    course_code: str = Field(min_length=1, max_length=30)
    title: str = Field(min_length=1, max_length=200)
    due_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


async def safe_db(fn, *args, default=None):
    """Chat keeps working, without memory, if MongoDB is unreachable."""
    try:
        return await asyncio.to_thread(fn, *args)
    except Exception as e:
        print(f"MongoDB error: {e}")
        return default


@app.post("/chat", dependencies=protected)
async def chat(req: ChatRequest):
    past = await safe_db(mongo.get_history, req.session_id, 10, default=[])
    messages = [
        (HumanMessage if m["role"] == "user" else AIMessage)(m["content"]) for m in past
    ]
    messages.append(HumanMessage(req.message))
    await safe_db(mongo.save_message, req.session_id, "user", req.message)

    async def event_stream():
        answer, used = "", []
        try:
            async for chunk, meta in app.state.graph.astream(
                {"messages": messages},
                config={"recursion_limit": 12},
                stream_mode="messages",
            ):
                if meta.get("langgraph_node") == "agent" and isinstance(chunk, (AIMessage, AIMessageChunk)):
                    if chunk.content:
                        answer += chunk.content
                        yield {"event": "token", "data": json.dumps(chunk.content)}
                elif meta.get("langgraph_node") == "tools":
                    label = TOOL_LABELS.get(getattr(chunk, "name", None))
                    if label and label not in used:
                        used.append(label)
                        yield {"event": "tool", "data": json.dumps(label)}
        except Exception as e:
            print(f"Agent error: {e!r}")
            yield {"event": "error", "data": json.dumps(str(e))}
            return

        agents = used or ["chat"]
        await safe_db(mongo.save_message, req.session_id, "assistant", answer, agents)
        yield {"event": "done", "data": json.dumps({"agent_used": agents})}

    return EventSourceResponse(event_stream())


@app.get("/history/{session_id}", dependencies=protected)
async def history(session_id: str):
    out = []
    for m in await safe_db(mongo.get_history, session_id, default=[]):
        used = m.get("agent_used") or []
        out.append({
            "role": m["role"],
            "content": m["content"],
            "agent_used": [used] if isinstance(used, str) else used,
        })
    return out


@app.get("/stats", dependencies=protected)
async def stats():
    rows = await safe_db(mongo.get_query_stats)
    if rows is None:
        raise HTTPException(503, "MongoDB is unreachable")
    return [{"agent": r["_id"], "count": r["count"]} for r in rows]


@app.get("/deadlines", dependencies=protected)
def list_deadlines():
    return deadlines.load()


@app.post("/deadlines", dependencies=protected)
def add_deadline(d: Deadline):
    try:
        deadlines.add(d.course_code, d.title, d.due_date)
    except ValueError:
        raise HTTPException(422, "That date does not exist")
    return deadlines.load()


@app.delete("/deadlines", dependencies=protected)
def delete_deadline(d: Deadline):
    deadlines.remove(d.course_code, d.title, d.due_date)
    return deadlines.load()


@app.get("/notes", dependencies=protected)
def list_notes():
    if not config.NOTES_DIR.exists():
        return []
    return sorted(p.name for p in config.NOTES_DIR.iterdir()
                  if p.suffix.lower() in config.NOTE_SUFFIXES)


@app.post("/notes", dependencies=protected)
async def upload_note(file: UploadFile):
    name = Path((file.filename or "").replace("\\", "/")).name
    if not name or Path(name).suffix.lower() not in config.NOTE_SUFFIXES:
        raise HTTPException(415, "Upload a .pdf, .txt or .md file")
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "File is larger than 10 MB")
    config.NOTES_DIR.mkdir(parents=True, exist_ok=True)
    (config.NOTES_DIR / name).write_bytes(data)

    result = await app.state.call_tool("ingest_note", {"filename": name})
    if not result.isdigit():
        raise HTTPException(500, result)
    if result == "0":
        raise HTTPException(422, "No text found. Scanned PDFs need OCR first.")
    return {"name": name, "chunks": int(result)}


@app.get("/grades", dependencies=protected)
def grades():
    with SessionLocal() as db:
        return {
            "cgpa": compute_cgpa(db),
            "courses": [
                {"code": c.code, "title": c.title, "point": c.grade.grade_point,
                 "letter": c.grade.letter_grade}
                for c in db.query(Course).order_by(Course.title)
                if c.grade and c.grade.grade_point is not None
            ],
        }


@app.get("/health")
def health():
    return {"status": "ok"}
