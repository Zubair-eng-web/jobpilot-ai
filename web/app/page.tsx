"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, ErrorBox, PageTitle, Skeleton } from "@/components/ui";

type Dash = {
  jobs_total: number;
  applications_total: number;
  interviews: number;
  avg_match_score: number | null;
  status_counts: Record<string, number>;
  recent_applications: { id: number; title: string; company: string; status: string }[];
  top_jobs: { id: number; title: string; company: string; score: number | null; location: string }[];
  pending_tasks: number;
  unread_notifications: number;
};

export default function Dashboard() {
  const q = useQuery({ queryKey: ["dashboard"], queryFn: () => api<Dash>("/api/dashboard") });

  if (q.isPending) {
    return (
      <div>
        <PageTitle title="Dashboard" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-24" />)}
        </div>
      </div>
    );
  }
  if (q.error) return <ErrorBox message={q.error.message} onRetry={() => q.refetch()} />;

  const d = q.data;
  const cards = [
    { label: "Jobs discovered", value: d.jobs_total },
    { label: "Applications", value: d.applications_total },
    { label: "Interviews", value: d.interviews },
    { label: "Average match score", value: d.avg_match_score === null ? "-" : d.avg_match_score + "%" },
  ];

  return (
    <div>
      <PageTitle title="Dashboard" subtitle="Live numbers from your own data." />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((c) => (
          <Card key={c.label}>
            <p className="text-sm text-muted">{c.label}</p>
            <p className="mt-2 text-3xl font-semibold">{c.value}</p>
          </Card>
        ))}
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <p className="mb-3 font-medium">Top matches</p>
          {d.top_jobs.length === 0 ? (
            <p className="text-sm text-muted">No scored jobs yet. Ask the assistant to match jobs.</p>
          ) : (
            <ul className="divide-y divide-border">
              {d.top_jobs.map((j) => (
                <li key={j.id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{j.title}</p>
                    <p className="truncate text-xs text-muted">{j.company}{j.location ? " | " + j.location : ""}</p>
                  </div>
                  <span className="rounded-md bg-primary/15 px-2 py-0.5 text-xs font-medium text-primary-soft">{j.score ?? "-"}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <p className="mb-3 font-medium">Recent applications</p>
          {d.recent_applications.length === 0 ? (
            <p className="text-sm text-muted">No applications yet.</p>
          ) : (
            <ul className="divide-y divide-border">
              {d.recent_applications.map((a) => (
                <li key={a.id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{a.title}</p>
                    <p className="truncate text-xs text-muted">{a.company}</p>
                  </div>
                  <span className="rounded-md border border-border px-2 py-0.5 text-xs">{a.status}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <Card><p className="text-sm text-muted">Pending tasks for you</p><p className="mt-1 text-2xl font-semibold">{d.pending_tasks}</p></Card>
        <Card><p className="text-sm text-muted">Unread notifications</p><p className="mt-1 text-2xl font-semibold">{d.unread_notifications}</p></Card>
      </div>
    </div>
  );
}
