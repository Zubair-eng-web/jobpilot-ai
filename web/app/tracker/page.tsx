"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { AppRow } from "@/lib/types";
import { Card, EmptyState, ErrorBox, PageTitle, Skeleton } from "@/components/ui";
import JobDetail from "@/components/job-detail";

const COLUMNS = ["Queued", "NeedsUser", "Pending", "Applied", "Interview", "Rejected", "Selected"];

function day(v: string | null) {
  return v ? v.slice(0, 10) : "";
}

export default function Tracker() {
  const [open, setOpen] = useState<number | null>(null);
  const q = useQuery({ queryKey: ["applications"], queryFn: () => api<{ applications: AppRow[] }>("/api/applications") });

  if (q.isPending) return <div><PageTitle title="Application Tracker" /><div className="grid gap-3 md:grid-cols-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-40" />)}</div></div>;
  if (q.error) return <ErrorBox message={q.error.message} onRetry={() => q.refetch()} />;

  const rows = q.data.applications;
  const known = new Set(COLUMNS);
  const other = rows.filter((a) => !known.has(a.status));
  const cols = [...COLUMNS.map((c) => ({ name: c, items: rows.filter((a) => a.status === c) })), ...(other.length ? [{ name: "Other", items: other }] : [])];

  return (
    <div>
      <PageTitle title="Application Tracker" subtitle="Read-only board of your applications by status. Status changes still go through the AI Assistant." />
      {rows.length === 0 ? (
        <EmptyState title="No applications yet" hint="Applications appear here once you apply to a job or queue one for approval." />
      ) : (
        <div className="flex gap-3 overflow-x-auto pb-3">
          {cols.map((c) => (
            <div key={c.name} className="w-64 shrink-0 rounded-xl border border-border bg-card/60 p-3">
              <div className="mb-3 flex items-center justify-between text-sm">
                <span className="font-medium">{c.name}</span>
                <span className="rounded-md bg-border px-1.5 text-xs">{c.items.length}</span>
              </div>
              <div className="space-y-2">
                {c.items.length === 0 ? <p className="text-xs text-muted">Empty</p> : null}
                {c.items.map((a) => (
                  <button key={a.id} onClick={() => setOpen(a.job_id)} className="w-full rounded-lg border border-border bg-bg p-3 text-left hover:border-primary/60">
                    <p className="truncate text-sm font-medium">{a.title}</p>
                    <p className="truncate text-xs text-muted">{a.company}</p>
                    {a.updated_at ? <p className="mt-1 text-[11px] text-muted">Updated {day(a.updated_at)}</p> : null}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
      {open !== null ? <JobDetail id={open} onClose={() => setOpen(null)} /> : null}
    </div>
  );
}
