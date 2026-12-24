"""Chat history and usage analytics."""
import datetime
import os

from pymongo import MongoClient

from app import config  # noqa: F401  (loads .env)

_client = None


def get_db():
    global _client
    if _client is None:
        _client = MongoClient(
            os.getenv("MONGO_URI") or "mongodb://localhost:27017",
            serverSelectionTimeoutMS=5000,
        )
    return _client[os.getenv("MONGO_DB_NAME") or "academic_assistant"]


def save_message(session_id: str, role: str, content: str, agent_used: list[str] | None = None):
    get_db().messages.insert_one({
        "session_id": session_id,
        "role": role,
        "content": content,
        "agent_used": agent_used,
        "timestamp": datetime.datetime.now(datetime.timezone.utc),
    })


def get_history(session_id: str, limit: int = 20) -> list[dict]:
    cursor = (get_db().messages.find({"session_id": session_id})
              .sort("timestamp", -1).limit(limit))
    return list(reversed(list(cursor)))


def get_query_stats() -> list[dict]:
    """Answers per tool. The assistant message records which tools were used."""
    return list(get_db().messages.aggregate([
        {"$match": {"role": "assistant"}},
        {"$unwind": "$agent_used"},
        {"$group": {"_id": "$agent_used", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]))
