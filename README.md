# Agentic Academic Assistant

A study assistant that answers from your course notes (RAG), your grades (SQL)
and your deadlines, using a LangGraph agent that calls tools over MCP.

```
Next.js UI --SSE--> FastAPI --> LangGraph agent <--> Groq LLM
                       |              | MCP (stdio)
                    MongoDB       MCP server
                (history, stats)   |- search_notes       -> Chroma
                                   |- query_academic_db  -> Postgres
                                   |- calc_cgpa          -> Postgres
                                   |- check_deadline     -> deadlines.json
```

## Run it (Windows, PowerShell)

Needs Python 3.12 and Node.js LTS.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# first time only: copy .env.example .env   (then fill it in)
python check_setup.py
python seed_data.py
python -m app.ingest_notes
uvicorn app.main:app --port 8000
```

Second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

## Deploy

- Backend (Render or Railway): root `backend`, build `pip install -r requirements.txt`,
  start `python seed_data.py && python -m app.ingest_notes && uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
  Set the `.env` variables, `APP_PASSWORD`, `ALLOWED_ORIGINS` and `PYTHON_VERSION`.
  The embedding model needs a lot of memory; very small instances may crash.
  Uploaded notes, Chroma data and deadlines are lost on redeploy unless you attach a disk.
- Frontend (Vercel): root `frontend`, set `NEXT_PUBLIC_API_URL` to the backend URL.

## Limits

- One shared password, not per-user accounts. Single student.
- The SQL tool accepts one SELECT and runs it read-only on Postgres. For real data,
  also give it a database user that only has SELECT on `courses` and `grades`.
