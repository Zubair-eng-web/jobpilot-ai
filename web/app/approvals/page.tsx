"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { Job } from "@/lib/types";
import { Card, ErrorBox, PageTitle, Skeleton } from "@/components/ui";
import { DataView } from "@/components/data-view";

type Approval = {
  id: string; action: string; job_id: number; title: string; company: string;
  payload: { to_email?: string } | null; preview: unknown; status: string;
  created_at: string; expires_at: string; decided_at: string | null; result: unknown;
};
type Flags = { email_apply_enabled: boolean; auto_apply_enabled: boolean; ttl_minutes: number };
type AuditRow = { ts: string; event: string; approval_id: string | null; detail: string | null };

const LABEL: Record<string, string> = {
  email_apply: "Apply by email",
  career_apply: "Career-page apply (queued for your PC worker)",
  followup_send: "Send follow-up email",
};
const TONE: Record<string, string> = {
  pending: "text-warning", executing: "text-warning", executed: "text-success",
  failed: "text-danger", rejected: "text-muted", expired: "text-muted",
};

export default function ApprovalsPage() {
  const qc = useQueryClient();
  const flags = useQuery({ queryKey: ["ap-flags"], queryFn: () => api<Flags>("/api/approvals/flags") });
  const list = useQuery({ queryKey: ["approvals"], queryFn: () => api<{ items: Approval[] }>("/api/approvals"), refetchInterval: 15000 });
  const audit = useQuery({ queryKey: ["audit"], queryFn: () => api<{ items: AuditRow[] }>("/api/audit?limit=15") });
  const jobs = useQuery({ queryKey: ["jobs-pick"], queryFn: () => api<{ jobs: Job[] }>("/api/jobs?limit=100") });
  const [jobId, setJobId] = useState("");
  const [action, setAction] = useState("email_apply");
  const [email, setEmail] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState("");

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["approvals"] });
    qc.invalidateQueries({ queryKey: ["audit"] });
  };

  const prepare = useMutation({
    mutationFn: () =>
      api<Approval>("/api/approvals", {
        method: "POST",
        body: JSON.stringify({
          action,
          job_id: Number(jobId),
          to_email: action === "email_apply" && email.trim() ? email.trim() : null,
        }),
      }),
    onSuccess: () => { setErr(""); refresh(); },
    onError: (e) => setErr(e.message),
  });

  async function decide(a: Approval, kind: "approve" | "reject") {
    setErr("");
    if (kind === "approve") {
      const msg = a.action === "email_apply"
        ? "Send the application email to " + (a.payload?.to_email ?? "?") + " now?"
        : a.action === "followup_send"
        ? "Send the follow-up email to " + (a.payload?.to_email ?? "?") + " now?"
        : "Queue this application for your PC worker now?";
      if (!window.confirm(msg)) return;
    }
    setBusy(a.id);
    try {
      await api("/api/approvals/" + a.id + "/" + kind, { method: "POST" });
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy("");
      refresh();
    }
  }

  const btn = "rounded-lg border border-border px-3 py-1.5 text-sm hover:bg-border/40 disabled:opacity-50";

  return (
    <div>
      <PageTitle title="Approval Center" subtitle="Real submits need a one-time approval created and checked on the server. Nothing is sent until you press Approve." />

      <Card className="mb-6">
        <p className="text-sm">
          Email apply: <b className={flags.data?.email_apply_enabled ? "text-warning" : "text-muted"}>{flags.data ? (flags.data.email_apply_enabled ? "ENABLED in .env" : "OFF in .env") : "..."}</b>
          {" | "}
          Career-page apply: <b className={flags.data?.auto_apply_enabled ? "text-warning" : "text-muted"}>{flags.data ? (flags.data.auto_apply_enabled ? "ENABLED in .env" : "OFF in .env") : "..."}</b>
        </p>
        <p className="mt-1 text-xs text-muted">
          While a switch is OFF you can prepare and review approvals, but Approve is refused by the server. Approvals expire after {flags.data?.ttl_minutes ?? 10} minutes and work only once.
        </p>
      </Card>

      <Card className="mb-6">
        <h2 className="mb-3 font-medium">Prepare an approval</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="text-sm">
            <span className="mb-1 block text-muted">Job</span>
            <select value={jobId} onChange={(e) => setJobId(e.target.value)} className="w-full rounded-lg border border-border bg-card px-3 py-2 text-sm">
              <option value="">Select a job...</option>
              {(jobs.data?.jobs ?? []).map((j) => (
                <option key={j.id} value={j.id}>{j.title} | {j.company}</option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block text-muted">Action</span>
            <select value={action} onChange={(e) => setAction(e.target.value)} className="w-full rounded-lg border border-border bg-card px-3 py-2 text-sm">
              <option value="email_apply">Apply by email</option>
              <option value="career_apply">Career-page apply (PC worker)</option>
            </select>
          </label>
          {action === "email_apply" ? (
            <label className="text-sm sm:col-span-2">
              <span className="mb-1 block text-muted">Recipient email (leave empty to use an HR email found in the job description)</span>
              <input value={email} onChange={(e) => setEmail(e.target.value)} maxLength={200} placeholder="hr@company.com"
                className="w-full rounded-lg border border-border bg-card px-3 py-2 text-sm" />
            </label>
          ) : null}
        </div>
        <button onClick={() => prepare.mutate()} disabled={!jobId || prepare.isPending}
          className="mt-4 rounded-lg bg-primary px-4 py-2 text-sm text-white hover:opacity-90 disabled:opacity-50">
          {prepare.isPending ? "Preparing..." : "Prepare approval (sends nothing)"}
        </button>
        {err ? <p className="mt-3 text-sm text-danger">{err}</p> : null}
      </Card>

      <h2 className="mb-3 font-medium">Approvals</h2>
      {list.isPending ? <Skeleton className="h-24 w-full" /> : null}
      {list.error ? <ErrorBox message={list.error.message} onRetry={() => list.refetch()} /> : null}
      {list.data && list.data.items.length === 0 ? <Card><p className="text-sm text-muted">No approvals yet.</p></Card> : null}
      <div className="mb-8 space-y-3">
        {(list.data?.items ?? []).map((a) => (
          <Card key={a.id}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="truncate font-medium">{a.title}</p>
                <p className="text-sm text-muted">{a.company} | {LABEL[a.action] ?? a.action}</p>
              </div>
              <span className={"text-sm font-medium " + (TONE[a.status] ?? "")}>{a.status}</span>
            </div>
            <div className="mt-3 border-t border-border pt-3"><DataView data={a.preview} /></div>
            {a.result ? <div className="mt-3 border-t border-border pt-3"><p className="mb-1 text-xs font-medium uppercase tracking-wide text-muted">Result</p><DataView data={a.result} /></div> : null}
            {a.status === "pending" ? (
              <div className="mt-4 flex gap-2">
                <button className={btn} disabled={busy === a.id} onClick={() => decide(a, "approve")}>Approve</button>
                <button className={btn} disabled={busy === a.id} onClick={() => decide(a, "reject")}>Reject</button>
              </div>
            ) : null}
          </Card>
        ))}
      </div>

      <h2 className="mb-3 font-medium">Recent audit log</h2>
      <Card>
        {audit.data && audit.data.items.length === 0 ? <p className="text-sm text-muted">No events yet.</p> : null}
        <ul className="divide-y divide-border text-sm">
          {(audit.data?.items ?? []).map((r, i) => (
            <li key={i} className="flex flex-wrap gap-x-3 py-1.5">
              <span className="text-xs text-muted">{r.ts.replace("T", " ").slice(0, 19)}</span>
              <span className="font-medium">{r.event}</span>
              <span className="truncate text-muted">{r.detail}</span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
