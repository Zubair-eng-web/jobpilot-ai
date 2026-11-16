"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { api } from "@/lib/api";
import type { Job } from "@/lib/types";
import { Card, EmptyState, ErrorBox, PageTitle, Skeleton } from "@/components/ui";
import { DataView } from "@/components/data-view";

type DocFile = { path: string; name: string; size: number; modified: number };

export default function DocumentsPage() {
  const qc = useQueryClient();
  const files = useQuery({ queryKey: ["docs"], queryFn: () => api<{ items: DocFile[] }>("/api/documents") });
  const jobs = useQuery({ queryKey: ["jobs-pick"], queryFn: () => api<{ jobs: Job[] }>("/api/jobs?limit=100") });
  const [jobId, setJobId] = useState("");

  const gen = useMutation({
    mutationFn: () => api<{ result: unknown }>("/api/documents/generate/" + jobId, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["docs"] }),
  });

  return (
    <div>
      <PageTitle title="Documents" subtitle="Tailored resume and cover letter use only facts from your real resume. Review every file before sending." />
      <Card className="mb-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <label className="flex-1 text-sm">
            <span className="mb-1 block text-muted">Job</span>
            <select value={jobId} onChange={(e) => setJobId(e.target.value)}
              className="w-full rounded-lg border border-border bg-card px-3 py-2 text-sm">
              <option value="">Select a job...</option>
              {(jobs.data?.jobs ?? []).map((j) => (
                <option key={j.id} value={j.id}>{j.title} | {j.company}</option>
              ))}
            </select>
          </label>
          <button onClick={() => gen.mutate()} disabled={!jobId || gen.isPending}
            className="rounded-lg bg-primary px-4 py-2 text-sm text-white hover:opacity-90 disabled:opacity-50">
            {gen.isPending ? "Generating (up to 1 min)..." : "Generate documents"}
          </button>
        </div>
        {gen.error ? <p className="mt-3 text-sm text-danger">{gen.error.message}</p> : null}
        {gen.data ? <div className="mt-4 border-t border-border pt-4"><DataView data={gen.data.result} /></div> : null}
      </Card>

      <Card>
        <h2 className="mb-3 font-medium">Generated files</h2>
        {files.isPending ? <Skeleton className="h-24 w-full" /> : null}
        {files.error ? <ErrorBox message={files.error.message} onRetry={() => files.refetch()} /> : null}
        {files.data && files.data.items.length === 0 ? <EmptyState title="No generated files yet" hint="Pick a job above and press Generate documents." /> : null}
        <ul className="divide-y divide-border">
          {(files.data?.items ?? []).map((f) => (
            <li key={f.path} className="flex items-center justify-between gap-3 py-2 text-sm">
              <div className="min-w-0">
                <p className="truncate">{f.name}</p>
                <p className="text-xs text-muted">{(f.size / 1024).toFixed(0)} KB | {new Date(f.modified * 1000).toLocaleString()}</p>
              </div>
              <a href={"/api/documents/file?path=" + encodeURIComponent(f.path)}
                className="flex items-center gap-1 rounded-lg border border-border px-3 py-1.5 hover:bg-border/40">
                <Download size={14} /> Download
              </a>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
