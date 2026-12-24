"use client";

import { useCallback, useEffect, useState } from "react";
import { AGENT_LABEL, api } from "./lib";

/** Loads JSON from `path`; `run` performs a change and reports errors. */
function useData<T>(path: string, initial: T) {
  const [data, setData] = useState<T>(initial);
  const [error, setError] = useState("");

  const reload = useCallback(async () => {
    try {
      setData(await (await api(path)).json());
      setError("");
    } catch (e) {
      setError((e as Error).message);
    }
  }, [path]);

  useEffect(() => { reload(); }, [reload]);

  async function run(fn: () => Promise<unknown>) {
    setError("");
    try {
      await fn();
      await reload();
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return { data, error, run };
}

const Problem = ({ text }: { text: string }) =>
  text ? <p role="alert" className="text-red-700">{text}</p> : null;

const COLORS: Record<string, string> = { rag: "#2b4acb", sql: "#ffc93c", deadline: "#ff6b4a", chat: "#9b7bff" };

type Grades = { cgpa: number; courses: { code: string; title: string; point: number; letter: string }[] };

export function Dashboard() {
  const stats = useData<{ agent: string; count: number }[]>("/stats", []);
  const grades = useData<Grades>("/grades", { cgpa: 0, courses: [] });
  const due = useData<Deadline[]>("/deadlines", []);
  const notes = useData<string[]>("/notes", []);

  const total = stats.data.reduce((sum, d) => sum + d.count, 0);
  const today = new Date().toLocaleDateString("en-CA");
  const upcoming = due.data.filter((d) => d.due_date >= today);
  const next = upcoming[0];

  let end = 0;
  const slices = stats.data.map((d) => {
    const start = end;
    end += (d.count / total) * 100;
    return `${COLORS[d.agent] ?? "#888"} ${start}% ${end}%`;
  });

  const cards = [
    { label: "CGPA", value: grades.data.cgpa || "-", style: "bg-[#2b4acb] text-white -rotate-2" },
    { label: "Answers given", value: total, style: "bg-[#ffe66b] rotate-1" },
    { label: "Note files", value: notes.data.length, style: "bg-[#d9ccff] -rotate-1" },
    { label: "Upcoming deadlines", value: upcoming.length, style: "bg-[#ffd3c4] rotate-2" },
  ];

  return (
    <section className="space-y-6 px-1 pb-3">
      <Problem text={stats.error || grades.error} />
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {cards.map((c) => (
          <div key={c.label} className={`card ${c.style}`}>
            <p className="display text-4xl">{c.value}</p>
            <p>{c.label}</p>
          </div>
        ))}
      </div>

      <div className="card bg-[#17233f] text-white">
        <h2 className="display text-xl">Next up</h2>
        <p>{next ? `${next.course_code}: ${next.title}, due ${next.due_date}` : "Nothing coming up. Add a deadline in the Deadlines tab."}</p>
      </div>

      <div className="grid sm:grid-cols-2 gap-4">
        <div className="card">
          <h2 className="display text-xl mb-3">What you ask about</h2>
          {total === 0 ? <p>No questions yet. Ask one in Chat.</p> : (
            <div className="flex items-center gap-5">
              <div className="donut" aria-hidden="true" style={{ background: `conic-gradient(${slices.join(",")})` }} />
              <ul>
                {stats.data.map((d) => (
                  <li key={d.agent} className="flex items-center gap-2">
                    <span className="w-3 h-3 rounded-full" style={{ background: COLORS[d.agent] ?? "#888" }} />
                    {AGENT_LABEL[d.agent] ?? d.agent}: {d.count}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
        <div className="card space-y-2">
          <h2 className="display text-xl">Grade points</h2>
          {grades.data.courses.map((c) => (
            <div key={c.code}>
              <div className="flex justify-between gap-2 text-sm"><span>{c.title}</span><span>{c.letter}</span></div>
              <div className="h-2 rounded-full bg-[#f1edff]">
                <div className="h-2 rounded-full" style={{ width: `${c.point * 10}%`, background: "#2b4acb" }} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

type Deadline = { course_code: string; title: string; due_date: string };
const EMPTY: Deadline = { course_code: "", title: "", due_date: "" };

export function Deadlines() {
  const { data, error, run } = useData<Deadline[]>("/deadlines", []);
  const [form, setForm] = useState(EMPTY);
  const complete = form.course_code && form.title && form.due_date;

  const send = (method: string, body: Deadline) =>
    api("/deadlines", { method, body: JSON.stringify(body) });

  return (
    <section className="space-y-3">
      <h2 className="font-bold">Deadlines</h2>
      <div className="flex flex-wrap gap-2">
        <input className="field w-32" placeholder="Course code" value={form.course_code}
          onChange={(e) => setForm({ ...form, course_code: e.target.value })} />
        <input className="field flex-1" placeholder="What is due" value={form.title}
          onChange={(e) => setForm({ ...form, title: e.target.value })} />
        <input className="field" type="date" aria-label="Due date" value={form.due_date}
          onChange={(e) => setForm({ ...form, due_date: e.target.value })} />
        <button className="btn" disabled={!complete}
          onClick={() => run(async () => { await send("POST", form); setForm(EMPTY); })}>
          Add deadline
        </button>
      </div>
      <Problem text={error} />
      <ul>
        {data.map((d, i) => (
          <li key={i} className="flex justify-between gap-3 py-2 border-b" style={{ borderColor: "var(--rule)" }}>
            <span>{d.due_date} {d.course_code}: {d.title}</span>
            <button className="underline" onClick={() => run(() => send("DELETE", d))}>Delete</button>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function Notes() {
  const { data, error, run } = useData<string[]>("/notes", []);
  const [busy, setBusy] = useState(false);

  async function upload(file: File) {
    setBusy(true);
    const body = new FormData();
    body.append("file", file);
    await run(() => api("/notes", { method: "POST", body }));
    setBusy(false);
  }

  return (
    <section className="space-y-3">
      <h2 className="font-bold">Course notes</h2>
      <label className="block">
        Add a PDF, text or Markdown file (up to 10 MB)
        <input className="block mt-2" type="file" accept=".pdf,.txt,.md" disabled={busy}
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) upload(file);
            e.target.value = "";
          }} />
      </label>
      {busy && <p>Indexing the file…</p>}
      <Problem text={error} />
      <ul className="list-disc pl-5">{data.map((n) => <li key={n}>{n}</li>)}</ul>
    </section>
  );
}
