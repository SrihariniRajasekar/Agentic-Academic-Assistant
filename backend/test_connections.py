import os
from dotenv import load_dotenv
load_dotenv()
try:
    from sqlalchemy import create_engine, text
    engine = create_engine(os.environ["DATABASE_URL"])
    with engine.connect() as conn:
        conn.execute(text("SELECT 1")).fetchone()
    print("[OK] Postgres (Neon) connection successful")
except Exception as e:
    print(f"[FAIL] Postgres connection failed: {e}")
try:
    from pymongo import MongoClient
    client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    print("[OK] MongoDB (Atlas) connection successful")
except Exception as e:
    print(f"[FAIL] MongoDB connection failed: {e}")
