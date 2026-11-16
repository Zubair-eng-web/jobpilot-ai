"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { Loader2, Plus, Send, Trash2, Wrench } from "lucide-react";

type Conv = { id: string; title: string; updated_at: string };
type Msg = { role: "user" | "assistant"; content: string };

const soft = "bg-[color-mix(in_srgb,currentColor_7%,transparent)]";
const line = "border border-[color-mix(in_srgb,currentColor_15%,transparent)]";

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, { credentials: "include", ...init });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`.slice(0, 200));
  return r.json();
}

export default function AssistantPage() {
  const [convs, setConvs] = useState<Conv[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [tools, setTools] = useState<string[]>([]);
  const [err, setErr] = useState("");
  const bottom = useRef<HTMLDivElement>(null);

  const loadConvs = useCallback(async () => {
    try {
      setConvs((await api<{ items: Conv[] }>("/api/chat/conversations")).items);
    } catch (e) {
      setErr(String(e));
    }
  }, []);

  useEffect(() => { loadConvs(); }, [loadConvs]);
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, tools]);

  const openConv = async (id: string) => {
    if (busy) return;
    setActive(id);
    setErr("");
    try {
      const d = await api<{ items: Msg[] }>(`/api/chat/conversations/${id}/messages`);
      setMsgs(d.items);
    } catch (e) {
      setErr(String(e));
    }
  };

  const newChat = () => { if (!busy) { setActive(null); setMsgs([]); setErr(""); } };

  const delConv = async (id: string) => {
    if (busy) return;
    await api(`/api/chat/conversations/${id}`, { method: "DELETE" });
    if (active === id) newChat();
    loadConvs();
  };

  const patchLast = (fn: (c: string) => string) =>
    setMsgs((m) => m.map((x, i) => (i === m.length - 1 ? { ...x, content: fn(x.content) } : x)));

  const handle = (ev: { type: string; text?: string; name?: string; status?: string; message?: string }) => {
    if (ev.type === "delta") patchLast((c) => c + (ev.text ?? ""));
    else if (ev.type === "tool")
      setTools((t) => (ev.status === "running" ? [...t, ev.name ?? ""] : t.filter((n) => n !== ev.name)));
    else if (ev.type === "error") patchLast(() => "⚠️ " + (ev.message ?? "Error"));
  };

  const send = async () => {
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    setBusy(true);
    setErr("");
    setTools([]);
    try {
      let id = active;
      if (!id) {
        const c = await api<Conv>("/api/chat/conversations", { method: "POST" });
        id = c.id;
        setActive(id);
      }
      setMsgs((m) => [...m, { role: "user", content: text }, { role: "assistant", content: "" }]);
      const res = await fetch(`/api/chat/conversations/${id}/stream`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      if (!res.ok || !res.body) throw new Error("Server error " + res.status);
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const parts = buf.split("\n\n");
        buf = parts.pop() ?? "";
        for (const p of parts) if (p.startsWith("data: ")) handle(JSON.parse(p.slice(6)));
      }
    } catch (e) {
      setErr(String(e));
    } finally {
      setBusy(false);
      setTools([]);
      loadConvs();
    }
  };

  return (
    <div className="flex h-[calc(100dvh-9rem)] gap-4">
      <aside className={`hidden w-64 shrink-0 flex-col rounded-xl p-2 md:flex ${line}`}>
        <button onClick={newChat} className={`mb-2 flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium ${soft}`}>
          <Plus size={16} /> New chat
        </button>
        <div className="flex-1 space-y-1 overflow-y-auto">
          {convs.length === 0 && <p className="px-3 py-2 text-xs opacity-60">No chats yet.</p>}
          {convs.map((c) => (
            <div key={c.id} className={`group flex items-center gap-1 rounded-lg px-3 py-2 text-sm ${c.id === active ? soft : ""}`}>
              <button onClick={() => openConv(c.id)} className="flex-1 truncate text-left">{c.title}</button>
              <button onClick={() => delConv(c.id)} aria-label="Delete chat" className="opacity-0 group-hover:opacity-60 hover:!opacity-100">
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>
      </aside>

      <section className={`flex min-w-0 flex-1 flex-col rounded-xl ${line}`}>
        <div className="flex-1 space-y-4 overflow-y-auto p-4">
          {msgs.length === 0 && (
            <div className="mt-16 text-center opacity-70">
              <h1 className="text-xl font-semibold">AI Assistant</h1>
              <p className="mt-1 text-sm">Poochho: "meri top jobs dikhao", "remote internships dhoondo", "follow-ups kaun se due hain?"</p>
            </div>
          )}
          {msgs.map((m, i) => (
            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[85%] rounded-2xl px-4 py-2 text-sm leading-relaxed ${m.role === "user" ? soft : line}`}>
                {m.role === "assistant" ? (
                  m.content ? (
                    <div className="space-y-2 [&_a]:underline [&_ol]:list-decimal [&_ol]:pl-5 [&_ul]:list-disc [&_ul]:pl-5">
                      <ReactMarkdown>{m.content}</ReactMarkdown>
                    </div>
                  ) : (
                    <Loader2 size={16} className="animate-spin opacity-60" />
                  )
                ) : (
                  <p className="whitespace-pre-wrap">{m.content}</p>
                )}
              </div>
            </div>
          ))}
          {tools.length > 0 && (
            <div className="flex items-center gap-2 text-xs opacity-70">
              <Wrench size={14} className="animate-pulse" /> Running: {tools.join(", ")}
            </div>
          )}
          <div ref={bottom} />
        </div>
        {err && <p className="px-4 pb-2 text-xs text-red-500">{err}</p>}
        <form onSubmit={(e) => { e.preventDefault(); send(); }} className={`flex items-end gap-2 border-t p-3 ${line} border-x-0 border-b-0`}>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
            rows={1}
            maxLength={4000}
            placeholder="Message JobPilot..."
            className={`max-h-32 min-h-10 flex-1 resize-none rounded-lg bg-transparent px-3 py-2 text-sm outline-none ${line}`}
          />
          <button type="submit" disabled={busy || !input.trim()} aria-label="Send" className={`rounded-lg p-2.5 disabled:opacity-40 ${soft}`}>
            <Send size={16} />
          </button>
        </form>
      </section>
    </div>
  );
}
