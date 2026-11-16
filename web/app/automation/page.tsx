"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, ErrorBox, PageTitle, Skeleton } from "@/components/ui";

type Auto = {
  flags: Record<string, boolean>;
  limits: Record<string, number | null>;
  schedule: { name: string; default: string; env: string; env_value: string | null }[];
  scheduler_runs: Record<string, { last_run: string; seconds: number | null; status: string }>;
};
type Integ = { database: { ok: boolean; message: string }; configured: Record<string, boolean> };
type AuditRow = { ts: string; event: string; approval_id: string | null; detail: string | null };
type TestRes = { ok: boolean; message: string };

const NAMES: [string, string][] = [["smtp", "SMTP (email sending)"], ["imap", "IMAP (inbox)"], ["gemini", "Gemini"], ["github", "GitHub"]];

export default function AutomationPage() {
  const auto = useQuery({ queryKey: ["automation"], queryFn: () => api<Auto>("/api/automation") });
  const integ = useQuery({ queryKey: ["integrations"], queryFn: () => api<Integ>("/api/integrations") });
  const audit = useQuery({ queryKey: ["audit-20"], queryFn: () => api<{ items: AuditRow[] }>("/api/audit?limit=20") });
  const [res, setRes] = useState<Record<string, TestRes>>({});
  const [busy, setBusy] = useState("");

  const IDS: Record<string, string> = {
    "Expiry scan": "expiry_scan", "Job search": "job_search", "Alert emails": "alert_reader",
    "Daily report": "daily_report", "GitHub digest": "github_digest",
    "Follow-up reminder": "followup_reminder", "Inbox check": "email_check",
  };
  function lastRun(name: string) {
    const r = auto.data?.scheduler_runs?.[IDS[name]];
    return r ? r.last_run.replace("T", " ").slice(0, 16) + " UTC (" + r.status + ")" : "never recorded";
  }

  async function test(name: string) {
    setBusy(name);
    try {
      const r = await api<TestRes>("/api/integrations/test/" + name, { method: "POST" });
      setRes((o) => ({ ...o, [name]: r }));
    } catch (e) {
      setRes((o) => ({ ...o, [name]: { ok: false, message: e instanceof Error ? e.message : String(e) } }));
    } finally {
      setBusy("");
    }
  }

  return (
    <div>
      <PageTitle title="Automation Center" subtitle="Safety switches, schedule, integration health and audit log. Status turns green only after a real test." />

      <h2 className="mb-3 font-medium">Safety switches (.env)</h2>
      {auto.isPending ? <Skeleton className="mb-6 h-20 w-full" /> : null}
      {auto.error ? <ErrorBox message={auto.error.message} onRetry={() => auto.refetch()} /> : null}
      {auto.data ? (
        <Card className="mb-8">
          <ul className="grid gap-2 sm:grid-cols-2">
            {Object.entries(auto.data.flags).map(([k, v]) => (
              <li key={k} className="flex items-center justify-between text-sm">
                <span>{k}</span>
                <b className={v ? "text-warning" : "text-muted"}>{v ? "ON" : "OFF"}</b>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-xs text-muted">
            Limits: match threshold {String(auto.data.limits.MATCH_THRESHOLD ?? "-")}, max applications per day {String(auto.data.limits.MAX_APPLICATIONS_PER_DAY ?? "-")}. Switches are changed in .env only, then restart.
          </p>
        </Card>
      ) : null}

      <h2 className="mb-3 font-medium">Integration health</h2>
      <Card className="mb-8">
        <p className="mb-3 flex items-center justify-between text-sm">
          <span>Database</span>
          {integ.data ? <b className={integ.data.database.ok ? "text-success" : "text-danger"}>{integ.data.database.message}</b> : <span className="text-muted">...</span>}
        </p>
        <ul className="divide-y divide-border">
          {NAMES.map(([k, label]) => {
            const cfg = integ.data?.configured[k];
            const r = res[k];
            return (
              <li key={k} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
                <div>
                  <p>{label}</p>
                  <p className={"text-xs " + (r ? (r.ok ? "text-success" : "text-danger") : "text-muted")}>
                    {r ? r.message : cfg === undefined ? "..." : cfg ? "Configured, not tested" : "Missing in .env"}
                  </p>
                </div>
                <button disabled={!cfg || busy === k} onClick={() => test(k)}
                  className="rounded-lg border border-border px-3 py-1.5 hover:bg-border/40 disabled:opacity-50">
                  {busy === k ? "Testing..." : "Test"}
                </button>
              </li>
            );
          })}
        </ul>
        <p className="mt-3 text-xs text-muted">Scheduler and worker run as separate programs, so their live status is not tracked yet.</p>
      </Card>

      <h2 className="mb-3 font-medium">Schedule (local machine time)</h2>
      <Card className="mb-8">
        <ul className="divide-y divide-border text-sm">
          {(auto.data?.schedule ?? []).map((s) => (
            <li key={s.name} className="flex justify-between py-1.5">
              <span>{s.name}</span>
              <span className="text-muted">
                (s.env_value ? s.env + "=" + s.env_value : "default " + s.default) + " | last run: " + lastRun(s.name)
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-muted">Recorded by the scheduler program each time a job fires. "ran" means it executed. Jobs handle their own errors, so check the scheduler terminal for failures.</p>
      </Card>

      <h2 className="mb-3 font-medium">Audit log</h2>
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
