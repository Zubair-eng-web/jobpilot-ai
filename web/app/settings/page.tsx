"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, ErrorBox, PageTitle, Skeleton } from "@/components/ui";

type Row = { name: string; source: string | null };
type Data = { panel_enabled: boolean; items: Row[] };

const NOTE: Record<string, string> = {
  GEMINI_API_KEY: "Tested with a real Gemini call before saving.",
  GITHUB_TOKEN: "Saved without a test. Use Test in Automation Center. Keep its permissions small.",
  SMTP_PASSWORD: "Saved without a test. Use Test in Automation Center.",
  IMAP_PASSWORD: "Saved without a test. Use Test in Automation Center.",
};

function KeyRow({ row, enabled, onDone }: { row: Row; enabled: boolean; onDone: () => void }) {
  const [val, setVal] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  async function save() {
    setBusy(true);
    setMsg(null);
    try {
      const r = await api<{ tested: boolean }>("/api/settings/keys/" + row.name, { method: "POST", body: JSON.stringify({ value: val.trim() }) });
      setVal("");
      setMsg({ ok: true, text: r.tested ? "Tested and saved." : "Saved." });
      onDone();
    } catch (e) {
      setMsg({ ok: false, text: e instanceof Error ? e.message : String(e) });
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!window.confirm("Remove the saved " + row.name + "? The .env value (if any) will be used again.")) return;
    setBusy(true);
    setMsg(null);
    try {
      await api("/api/settings/keys/" + row.name, { method: "DELETE" });
      setMsg({ ok: true, text: "Removed." });
      onDone();
    } catch (e) {
      setMsg({ ok: false, text: e instanceof Error ? e.message : String(e) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="py-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-medium">{row.name}</p>
        <span className="text-xs text-muted">Source: {row.source ?? "unknown"}</span>
      </div>
      <p className="mt-0.5 text-xs text-muted">{NOTE[row.name]}</p>
      <div className="mt-2 flex flex-col gap-2 sm:flex-row">
        <input type="password" autoComplete="off" value={val} onChange={(e) => setVal(e.target.value)} disabled={!enabled || busy}
          placeholder="Paste a new value (never shown again)" maxLength={500}
          className="flex-1 rounded-lg border border-border bg-card px-3 py-2 text-sm disabled:opacity-50" />
        <button onClick={save} disabled={!enabled || busy || val.trim().length < 8}
          className="rounded-lg bg-primary px-4 py-2 text-sm text-white hover:opacity-90 disabled:opacity-50">
          {busy ? "Working..." : "Save"}
        </button>
        <button onClick={remove} disabled={!enabled || busy}
          className="rounded-lg border border-border px-3 py-2 text-sm hover:bg-border/40 disabled:opacity-50">
          Remove saved
        </button>
      </div>
      {msg ? <p className={"mt-2 text-xs " + (msg.ok ? "text-success" : "text-danger")}>{msg.text}</p> : null}
    </li>
  );
}

export default function SettingsPage() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["keys"], queryFn: () => api<Data>("/api/settings/keys") });
  const refresh = () => qc.invalidateQueries({ queryKey: ["keys"] });

  return (
    <div>
      <PageTitle title="Settings" subtitle="API key panel. Keys are encrypted in the database, take priority over .env and are never shown again." />
      {q.isPending ? <Skeleton className="h-40 w-full" /> : null}
      {q.error ? <ErrorBox message={q.error.message} onRetry={() => q.refetch()} /> : null}
      {q.data ? (
        <Card>
          {!q.data.panel_enabled ? (
            <p className="mb-3 rounded-lg border border-warning/40 bg-warning/10 p-3 text-sm">
              The panel is read-only because APP_PASSWORD is not set. Set APP_PASSWORD and SECRETS_KEY in .env and restart the API to save keys here.
            </p>
          ) : null}
          <ul className="divide-y divide-border">
            {q.data.items.map((r) => <KeyRow key={r.name} row={r} enabled={q.data.panel_enabled} onDone={refresh} />)}
          </ul>
        </Card>
      ) : null}
    </div>
  );
}
