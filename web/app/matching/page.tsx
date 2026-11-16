"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Job } from "@/lib/types";
import { Card, EmptyState, ErrorBox, PageTitle, Skeleton } from "@/components/ui";
import JobDetail from "@/components/job-detail";

function barColor(s: number) {
  if (s >= 80) return "bg-success";
  if (s >= 60) return "bg-primary";
  if (s >= 40) return "bg-warning";
  return "bg-danger";
}

export default function Matching() {
  const [open, setOpen] = useState<number | null>(null);
  const q = useQuery({ queryKey: ["jobs", "ranked"], queryFn: () => api<{ jobs: Job[] }>("/api/jobs?limit=200") });

  if (q.isPending) return <div><PageTitle title="Job Matching" /><div className="space-y-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-16" />)}</div></div>;
  if (q.error) return <ErrorBox message={q.error.message} onRetry={() => q.refetch()} />;

  const all = q.data.jobs.filter((j) => !j.expired);
  const scored = all.filter((j) => j.score !== null).sort((a, b) => (b.score ?? 0) - (a.score ?? 0));
  const unscored = all.length - scored.length;

  return (
    <div>
      <PageTitle title="Job Matching" subtitle="Jobs ranked by your resume match score (0-100). Scores are estimates, not hiring decisions." />
      {unscored > 0 ? (
        <Card className="mb-4"><p className="text-sm text-muted">{unscored} job(s) are not scored yet. Ask the assistant: "match my jobs".</p></Card>
      ) : null}
      {scored.length === 0 ? (
        <EmptyState title="No scored jobs yet" hint={"Ask the AI Assistant: \"match my jobs\" to score your saved jobs."} />
      ) : (
        <div className="space-y-2">
          {scored.map((j, i) => (
            <button key={j.id} onClick={() => setOpen(j.id)} className="w-full rounded-xl border border-border bg-card p-4 text-left hover:border-primary/60">
              <div className="flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate font-medium"><span className="mr-2 text-muted">#{i + 1}</span>{j.title}</p>
                  <p className="truncate text-xs text-muted">{j.company}{j.location ? " | " + j.location : ""}</p>
                </div>
                <span className="text-lg font-semibold">{j.score}</span>
              </div>
              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-border">
                <div className={"h-full rounded-full " + barColor(j.score ?? 0)} style={{ width: Math.max(0, Math.min(100, j.score ?? 0)) + "%" }} />
              </div>
            </button>
          ))}
        </div>
      )}
      {open !== null ? <JobDetail id={open} onClose={() => setOpen(null)} /> : null}
    </div>
  );
}
