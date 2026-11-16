"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Job } from "@/lib/types";
import { Card, ErrorBox, PageTitle, Skeleton } from "@/components/ui";
import JobDetail from "@/components/job-detail";

function Chip({ on, label, onClick }: { on: boolean; label: string; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className={"rounded-full border px-3 py-1 text-xs transition-colors " + (on ? "border-primary bg-primary/15 text-primary-soft" : "border-border text-muted hover:text-fg")}
    >
      {label}
    </button>
  );
}

export default function FindJobs() {
  const [q, setQ] = useState("");
  const [remote, setRemote] = useState(false);
  const [onsite, setOnsite] = useState(false);
  const [internship, setInternship] = useState(false);
  const [international, setInternational] = useState(false);
  const [minScore, setMinScore] = useState(-1);
  const [hideExpired, setHideExpired] = useState(true);
  const [open, setOpen] = useState<number | null>(null);

  const params = new URLSearchParams({ q, min_score: String(minScore), limit: "200" });
  if (remote) params.set("remote", "true");
  if (onsite) params.set("onsite", "true");
  if (internship) params.set("internship", "true");
  if (international) params.set("international", "true");

  const query = useQuery({
    queryKey: ["jobs", q, remote, onsite, internship, international, minScore],
    queryFn: () => api<{ count: number; jobs: Job[] }>("/api/jobs?" + params.toString()),
  });
  const jobs = (query.data?.jobs ?? []).filter((j) => !(hideExpired && j.expired));

  return (
    <div>
      <PageTitle title="Find Jobs" subtitle="Your saved jobs. New jobs are discovered by the AI Assistant and the scheduler." />
      <Card className="mb-4">
        <div className="flex flex-wrap items-center gap-3">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search title, company, location"
            className="min-w-[220px] flex-1 rounded-lg border border-border bg-bg px-3 py-2 text-sm outline-none focus:border-primary"
          />
          <select
            value={minScore}
            onChange={(e) => setMinScore(Number(e.target.value))}
            className="rounded-lg border border-border bg-bg px-3 py-2 text-sm"
            aria-label="Minimum score"
          >
            <option value={-1}>Any score</option>
            <option value={40}>Score 40+</option>
            <option value={60}>Score 60+</option>
            <option value={80}>Score 80+</option>
          </select>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          <Chip on={remote} label="Remote" onClick={() => setRemote(!remote)} />
          <Chip on={onsite} label="Onsite" onClick={() => setOnsite(!onsite)} />
          <Chip on={internship} label="Internship" onClick={() => setInternship(!internship)} />
          <Chip on={international} label="International" onClick={() => setInternational(!international)} />
          <Chip on={hideExpired} label="Hide expired" onClick={() => setHideExpired(!hideExpired)} />
        </div>
      </Card>

      {query.isPending ? (
        <div className="space-y-3">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-16" />)}</div>
      ) : query.error ? (
        <ErrorBox message={query.error.message} onRetry={() => query.refetch()} />
      ) : jobs.length === 0 ? (
        <Card><p className="text-sm text-muted">No jobs match these filters. Try removing a filter, or ask the assistant to discover new jobs.</p></Card>
      ) : (
        <div className="space-y-2">
          <p className="text-xs text-muted">{jobs.length} job(s)</p>
          {jobs.map((j) => (
            <button
              key={j.id}
              onClick={() => setOpen(j.id)}
              className="flex w-full items-center justify-between gap-3 rounded-xl border border-border bg-card p-4 text-left hover:border-primary/60"
            >
              <div className="min-w-0">
                <p className="truncate font-medium">{j.title}</p>
                <p className="truncate text-xs text-muted">{j.company}{j.location ? " | " + j.location : ""}{j.site ? " | " + j.site : ""}</p>
                <div className="mt-2 flex flex-wrap gap-1.5 text-[11px]">
                  {j.remote ? <span className="rounded bg-success/15 px-1.5 py-0.5 text-success">Remote</span> : null}
                  {j.internship ? <span className="rounded bg-warning/15 px-1.5 py-0.5 text-warning">Internship</span> : null}
                  {j.international ? <span className="rounded bg-primary/15 px-1.5 py-0.5 text-primary-soft">International</span> : null}
                  {j.expired ? <span className="rounded bg-danger/15 px-1.5 py-0.5 text-danger">Expired</span> : null}
                  {j.application_status !== "Not applied" ? <span className="rounded border border-border px-1.5 py-0.5">{j.application_status}</span> : null}
                </div>
              </div>
              <span className="shrink-0 rounded-md bg-primary/15 px-2 py-1 text-sm font-medium text-primary-soft">{j.score ?? "-"}</span>
            </button>
          ))}
        </div>
      )}
      {open !== null ? <JobDetail id={open} onClose={() => setOpen(null)} /> : null}
    </div>
  );
}
