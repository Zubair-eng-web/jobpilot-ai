"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { AppRow } from "@/lib/types";
import { Card, ErrorBox, PageTitle, Skeleton } from "@/components/ui";
import { DataView } from "@/components/data-view";

type Row = Record<string, unknown>;
const appId = (r: Row) => Number(r.application_id ?? r.app_id ?? r.id);

export default function InterviewsPage() {
  const interviews = useQuery({
    queryKey: ["interview-apps"],
    queryFn: () => api<{ applications: AppRow[] }>("/api/applications?status=Interview"),
  });
  const due = useQuery({ queryKey: ["followups"], queryFn: () => api<{ items: Row[] }>("/api/followups") });
  const [out, setOut] = useState<Record<string, unknown>>({});
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const [note, setNote] = useState<Record<number, string>>({});

  async function run(key: string, path: string, after?: () => void) {
    setBusy(key);
    setErr("");
    try {
      const r = await api<{ result: unknown }>(path, { method: "POST" });
      setOut((o) => ({ ...o, [key]: r.result }));
      after?.();
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy("");
    }
  }

  const btn = "rounded-lg border border-border px-3 py-1.5 text-sm hover:bg-border/40 disabled:opacity-50";

  async function prepareSend(id: number, d: Record<string, unknown>) {
    setErr("");
    setBusy("send-" + id);
    try {
      await api("/api/approvals", {
        method: "POST",
        body: JSON.stringify({ action: "followup_send", application_id: id, to_email: d.to, subject: d.subject, body: d.body }),
      });
      setNote((n) => ({ ...n, [id]: "Approval prepared. Open Approval Center to review it and press Approve." }));
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy("");
    }
  }

  return (
    <div>
      <PageTitle title="Interviews & Follow-ups" subtitle="Prep questions and follow-up drafts are generated for you to review. Nothing is sent from this page." />
      {err ? <p className="mb-4 text-sm text-danger">{err}</p> : null}

      <h2 className="mb-3 font-medium">Interview preparation</h2>
      {interviews.isPending ? <Skeleton className="h-24 w-full" /> : null}
      {interviews.error ? <ErrorBox message={interviews.error.message} onRetry={() => interviews.refetch()} /> : null}
      {interviews.data && interviews.data.applications.length === 0 ? (
        <Card><p className="text-sm text-muted">No applications in Interview status.</p></Card>
      ) : null}
      <div className="mb-8 space-y-3">
        {(interviews.data?.applications ?? []).map((a) => {
          const key = "prep-" + a.job_id;
          return (
            <Card key={a.id}>
              <div className="flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate font-medium">{a.title}</p>
                  <p className="text-sm text-muted">{a.company}</p>
                </div>
                <button className={btn} disabled={busy === key} onClick={() => run(key, "/api/interviews/prep/" + a.job_id)}>
                  {busy === key ? "Generating..." : "Generate prep"}
                </button>
              </div>
              {out[key] !== undefined ? <div className="mt-4 border-t border-border pt-4"><DataView data={out[key]} /></div> : null}
            </Card>
          );
        })}
      </div>

      <h2 className="mb-3 font-medium">Follow-ups due</h2>
      {due.isPending ? <Skeleton className="h-24 w-full" /> : null}
      {due.error ? <ErrorBox message={due.error.message} onRetry={() => due.refetch()} /> : null}
      {due.data && due.data.items.length === 0 ? <Card><p className="text-sm text-muted">No follow-ups due.</p></Card> : null}
      <div className="space-y-3">
        {(due.data?.items ?? []).map((r, i) => {
          const id = appId(r);
          const dk = "draft-" + id;
          return (
            <Card key={i}>
              <DataView data={r} />
              {Number.isFinite(id) ? (
                <div className="mt-3 flex gap-2">
                  <button className={btn} disabled={busy === dk} onClick={() => run(dk, "/api/followups/" + id + "/draft")}>
                    {busy === dk ? "Drafting..." : "Draft follow-up"}
                  </button>
                  <button className={btn} disabled={busy === "done-" + id}
                    onClick={() => run("done-" + id, "/api/followups/" + id + "/done", () => due.refetch())}>
                    I sent it myself
                  </button>
                </div>
              ) : null}
              {out[dk] !== undefined ? <div className="mt-4 border-t border-border pt-4"><DataView data={out[dk]} /></div> : null}
              {(out[dk] as Record<string, unknown> | undefined)?.to ? (
                <div className="mt-3">
                  <button className={btn} disabled={busy === "send-" + id} onClick={() => prepareSend(id, out[dk] as Record<string, unknown>)}>
                    Prepare send approval
                  </button>
                  {note[id] ? <p className="mt-2 text-xs text-muted">{note[id]}</p> : null}
                </div>
              ) : null}
            </Card>
          );
        })}
      </div>
    </div>
  );
}
