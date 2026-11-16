"use client";

import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import { Card, ErrorBox, PageTitle, Skeleton } from "@/components/ui";

type Pt = { name: string; count: number };
type Data = {
  totals: { jobs: number; applications: number };
  score_buckets: Pt[]; sites: Pt[]; status: Pt[]; per_day: Pt[];
};

function Chart({ title, data }: { title: string; data: Pt[] }) {
  const empty = data.every((d) => d.count === 0);
  return (
    <Card>
      <h2 className="mb-3 font-medium">{title}</h2>
      {empty ? (
        <p className="py-10 text-center text-sm text-muted">No data yet.</p>
      ) : (
        <div className="h-60">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} margin={{ left: -20, right: 8 }}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} angle={data.length > 8 ? -35 : 0} textAnchor={data.length > 8 ? "end" : "middle"} height={data.length > 8 ? 50 : 30} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  );
}

export default function AnalyticsPage() {
  const q = useQuery({ queryKey: ["analytics"], queryFn: () => api<Data>("/api/analytics") });
  return (
    <div>
      <PageTitle title="Analytics & Reports" subtitle="Computed live from your database. Scores are estimates, not hiring decisions." />
      {q.isPending ? <Skeleton className="h-60 w-full" /> : null}
      {q.error ? <ErrorBox message={q.error.message} onRetry={() => q.refetch()} /> : null}
      {q.data ? (
        <>
          <p className="mb-4 text-sm text-muted">{q.data.totals.jobs} jobs | {q.data.totals.applications} applications</p>
          <div className="grid gap-4 lg:grid-cols-2">
            <Chart title="Match score distribution" data={q.data.score_buckets} />
            <Chart title="Applications by status" data={q.data.status} />
            <Chart title="Jobs by source" data={q.data.sites} />
            <Chart title="Applications, last 14 days" data={q.data.per_day} />
          </div>
        </>
      ) : null}
    </div>
  );
}
