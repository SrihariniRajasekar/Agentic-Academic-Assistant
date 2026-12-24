"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { AGENT_LABEL, Unauthorized, api } from "./lib";
import { Dashboard, Deadlines, Notes } from "./panels";

type Message = { role: "user" | "assistant"; content: string; agents?: string[] };
const VIEWS = ["Chat", "Deadlines", "Notes", "Dashboard"] as const;
const EXAMPLES = [
  "Explain normalization from my notes",
  "What's my CGPA and my weakest subject?",
  "What's due in the next two weeks?",
];

const newId = () => crypto.randomUUID();
// The model sometimes adds markers such as 【calc_cgpa】.
const clean = (text: string) => text.replace(/【[^】]*】/g, "");

export default function Page() {
  const [view, setView] = useState<(typeof VIEWS)[number]>("Chat");
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [session, setSession] = useState("");
  const [locked, setLocked] = useState(false);
  const [password, setPassword] = useState("");
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let id = "";
    try { id = localStorage.getItem("session") ?? ""; } catch {}
    setSession(id || newId());
  }, []);

  async function loadHistory(id: string) {
    try {
      const rows = await (await api(`/history/${id}`)).json();
      setMessages(rows.map((r: { role: Message["role"]; content: string; agent_used: string[] }) =>
        ({ role: r.role, content: r.content, agents: r.agent_used })));
      setLocked(false);
    } catch (e) {
      if (e instanceof Unauthorized) setLocked(true);
    }
  }

  useEffect(() => {
    if (!session) return;
    try { localStorage.setItem("session", session); } catch {}
    loadHistory(session);
  }, [session]);

  useEffect(() => { bottom.current?.scrollIntoView(); }, [messages, view]);

  const updateLast = (fn: (m: Message) => Message) =>
    setMessages((prev) => [...prev.slice(0, -1), fn(prev[prev.length - 1])]);

  async function send(question: string) {
    question = question.trim();
    if (!question || busy || !session) return;
    setInput("");
    setBusy(true);
    setMessages((prev) => [...prev,
      { role: "user", content: question },
      { role: "assistant", content: "", agents: [] }]);

    try {
      const res = await api("/chat", {
        method: "POST",
        body: JSON.stringify({ session_id: session, message: question }),
      });
      const reader = res.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        // A network chunk can end mid-frame, so keep the remainder.
        buffer = (buffer + decoder.decode(value, { stream: true })).replace(/\r\n/g, "\n");
        const frames = buffer.split("\n\n");
        buffer = frames.pop() ?? "";

        for (const frame of frames) {
          let event = "";
          let data = "";
          for (const line of frame.split("\n")) {
            if (line.startsWith("event:")) event = line.slice(6).trim();
            else if (line.startsWith("data:")) data += line.slice(5).trim();
          }
          if (!data) continue; // keep-alive pings
          const payload = JSON.parse(data);
          if (event === "token") updateLast((m) => ({ ...m, content: m.content + payload }));
          if (event === "tool") updateLast((m) => ({ ...m, agents: [...(m.agents ?? []), payload] }));
          if (event === "done") updateLast((m) => ({ ...m, agents: payload.agent_used }));
          if (event === "error") updateLast((m) => ({ ...m, content: `${m.content}\n\nSomething went wrong: ${payload}` }));
        }
      }
    } catch (e) {
      if (e instanceof Unauthorized) setLocked(true);
      updateLast((m) => ({ ...m, content: (e as Error).message }));
    } finally {
      setBusy(false);
    }
  }

  if (locked) {
    return (
      <form className="max-w-sm mx-auto p-6 space-y-3" onSubmit={(e) => {
        e.preventDefault();
        sessionStorage.setItem("password", password);
        loadHistory(session);
      }}>
        <label className="block">App password
          <input className="field block w-full mt-1" type="password" value={password}
            onChange={(e) => setPassword(e.target.value)} />
        </label>
        <button className="btn">Unlock</button>
      </form>
    );
  }

  return (
    <main className="sheet max-w-4xl mx-auto my-3 px-5 flex flex-col h-[calc(100dvh-2rem)]">
      <header className="py-4 flex flex-wrap items-center justify-between gap-2 border-b" style={{ borderColor: "var(--rule)" }}>
        <h1 className="display text-2xl">Academic Assistant</h1>
        <nav className="flex flex-wrap gap-2">
          {VIEWS.map((v) => (
            <button key={v} onClick={() => setView(v)} aria-current={view === v ? "page" : undefined}
              className="pill">{v}</button>
          ))}
        </nav>
      </header>

      {view !== "Chat" ? (
        <div className="flex-1 overflow-y-auto py-4">
          {view === "Deadlines" ? <Deadlines /> : view === "Notes" ? <Notes /> : <Dashboard />}
        </div>
      ) : (
        <>
          <div className="flex-1 overflow-y-auto py-4 space-y-5">
            {messages.length === 0 && (
              <div className="text-center space-y-8 pt-4">
                <div className="flex flex-wrap items-center justify-center gap-4">
                  <h2 className="display text-5xl sm:text-6xl">What are we<br />studying today?</h2>
                  <div className="sticker" aria-hidden="true">ask me<br />anything</div>
                </div>
                <div className="grid gap-4 sm:grid-cols-3 px-2 pb-3">
                  {EXAMPLES.map((q, i) => (
                    <button key={q} className={`tile ${["-rotate-3 bg-[#2b4acb] text-white", "bg-[#ffe66b]", "rotate-3 bg-[#17233f] text-white"][i]}`}
                      onClick={() => send(q)}>
                      <span className="display text-3xl">{["Notes", "Grades", "Deadlines"][i]}</span>
                      <span>{q}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
            {messages.map((m, i) => m.role === "user" ? (
              <p key={i} className="ml-auto w-fit max-w-[85%] rounded-lg px-3 py-2 whitespace-pre-wrap break-words"
                style={{ background: "#e3e9fb" }}>{m.content}</p>
            ) : (
              <div key={i} className="answer break-words">
                {m.content ? (
                  <>
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{clean(m.content)}</ReactMarkdown>
                    <button className="pill text-sm" onClick={() => navigator.clipboard.writeText(clean(m.content))}>Copy answer</button>
                  </>
                ) : busy && i === messages.length - 1 ? (
                  <div className="dots" role="status" aria-label="Working on it"><i /><i /><i /></div>
                ) : null}
                {!!m.agents?.length && (
                  <p className="text-sm">Source: {m.agents.map((a) => (
                    <span key={a} className="mr-2 px-1" style={{ background: "var(--marker)" }}>{AGENT_LABEL[a] ?? a}</span>
                  ))}</p>
                )}
              </div>
            ))}
            <div ref={bottom} />
          </div>

          {messages.length > 0 && (
            <div className="flex gap-2 overflow-x-auto pb-2">
              {EXAMPLES.map((q) => (
                <button key={q} className="pill text-sm whitespace-nowrap" disabled={busy} onClick={() => send(q)}>{q}</button>
              ))}
            </div>
          )}
          <div className="flex gap-2 pb-4">
            <input className="field flex-1" value={input} placeholder="Ask a question"
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send(input)} />
            <button className="btn" disabled={busy} onClick={() => send(input)}>Send</button>
            <button className="underline" disabled={busy}
              onClick={() => { setMessages([]); setSession(newId()); }}>New chat</button>
          </div>
        </>
      )}
    </main>
  );
}
