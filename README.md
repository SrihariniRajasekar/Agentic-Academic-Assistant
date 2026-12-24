# 🎓 Agentic Academic Assistant

A chatbot for students. Ask a question in plain English and it looks in the right place for the answer:
your **course notes**, your **grades** or your **deadlines**.

## What you can ask

| You ask | It looks in |
|---|---|
| "Explain normalization from my notes" | Your uploaded notes (and tells you the file and page) |
| "What's my CGPA and my weakest subject?" | Your grades database |
| "What's due in the next two weeks?" | Your deadline list |

## Features

- 💬 Chat that types out answers live and remembers the conversation
- 📄 Upload your own notes (PDF, text or Markdown)
- ⏰ Add and delete deadlines
- 📊 Dashboard with CGPA, grade points, deadlines and usage

<!--
## Screenshots

Put the images in a "screenshots" folder, then delete the two comment lines around this section.

![Home](screenshots/home.png)
![Chat](screenshots/chat.png)
![Dashboard](screenshots/dashboard.png)
-->

## How it works

1. You type a question.
2. An AI agent decides which tool it needs. It can use more than one.
3. The tool fetches the information.
4. The AI writes the answer using what was found.

```
You → Web app → Backend → AI agent → Tools → Notes / Grades / Deadlines
```

## Built with

| Part | Technology |
|---|---|
| Web app | Next.js, React, Tailwind CSS |
| Backend | Python, FastAPI |
| AI agent | LangGraph, with a language model hosted on Groq |
| Connecting tools | MCP (Model Context Protocol) |
| Searching notes | Chroma and HuggingFace embeddings |
| Grades | PostgreSQL |
| Chat history | MongoDB |

## Run it on your computer (Windows)

**You need:** [Python 3.12](https://www.python.org/downloads/), [Node.js](https://nodejs.org/),
a free [Groq API key](https://console.groq.com/keys) and a MongoDB database
([Atlas](https://www.mongodb.com/atlas) has a free tier). PostgreSQL is optional:
without it, a local file is used.

### 1. Download the project

```powershell
git clone https://github.com/SrihariniRajasekar/Agentic-Academic-Assistant.git
cd Agentic-Academic-Assistant
```

### 2. Set up the backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

Open `.env`, add your `GROQ_API_KEY` and `MONGO_URI`, and save. Then run:

```powershell
.\.venv\Scripts\python.exe check_setup.py
.\.venv\Scripts\python.exe seed_data.py
.\.venv\Scripts\python.exe -m app.ingest_notes
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

`seed_data.py` adds **sample** grades. Edit that file to use your own.

### 3. Start the web app

Open a second terminal in the project folder:

```powershell
cd frontend
npm install
npm run dev
```

Now open **http://localhost:3000** 🎉

Website:

<img width="956" height="472" alt="image" src="https://github.com/user-attachments/assets/0f2906a2-6a02-4aaa-86ca-d888e55f71c2" />

<img width="956" height="467" alt="image" src="https://github.com/user-attachments/assets/ce2f45a3-c0a0-4e46-813d-3c23b14bea69" />

<img width="959" height="470" alt="image" src="https://github.com/user-attachments/assets/627e3e73-3192-4c97-bc86-099314e366b8" />

<img width="959" height="467" alt="image" src="https://github.com/user-attachments/assets/c92d469c-8f82-40eb-8faf-77b89528424c" />



## Good to know

- Made for one student. There are no separate user accounts.
- It is not deployed online yet.
