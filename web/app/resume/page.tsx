"use client";

import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, ErrorBox, PageTitle, Skeleton } from "@/components/ui";
import { DataView } from "@/components/data-view";

export default function ResumePage() {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["resume"],
    queryFn: () => api<{ resume: Record<string, unknown> | null }>("/api/resume"),
  });
  const fileRef = useRef<HTMLInputElement>(null);
  const [role, setRole] = useState("");
  const [picked, setPicked] = useState<File | null>(null);

  const up = useMutation({
    mutationFn: async () => {
      if (!picked) throw new Error("Choose a PDF or DOCX file first");
      const url = "/api/resume/upload?filename=" + encodeURIComponent(picked.name) + "&target_role=" + encodeURIComponent(role);
      const res = await fetch(url, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/octet-stream" },
        body: picked,
      });
      if (!res.ok) {
        let m = "Upload failed (" + res.status + ")";
        try { const b = await res.json(); if (b.detail) m = String(b.detail); } catch {}
        throw new Error(m);
      }
      return res.json();
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["resume"] });
      setPicked(null);
      if (fileRef.current) fileRef.current.value = "";
    },
  });

  return (
    <div>
      <PageTitle title="Resume Analyzer" subtitle="Upload a text-based PDF or DOCX. Analysis uses Gemini and can take up to a minute." />
      <Card className="mb-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <label className="flex-1 text-sm">
            <span className="mb-1 block text-muted">Resume file (PDF or DOCX, max 5 MB)</span>
            <input ref={fileRef} type="file" accept=".pdf,.docx" onChange={(e) => setPicked(e.target.files?.[0] ?? null)}
              className="w-full rounded-lg border border-border bg-card px-3 py-2 text-sm" />
          </label>
          <label className="flex-1 text-sm">
            <span className="mb-1 block text-muted">Target role (optional)</span>
            <input value={role} onChange={(e) => setRole(e.target.value)} maxLength={100} placeholder="e.g. Full Stack Developer"
              className="w-full rounded-lg border border-border bg-card px-3 py-2 text-sm" />
          </label>
          <button onClick={() => up.mutate()} disabled={!picked || up.isPending}
            className="rounded-lg bg-primary px-4 py-2 text-sm text-white hover:opacity-90 disabled:opacity-50">
            {up.isPending ? "Analyzing..." : "Upload and analyze"}
          </button>
        </div>
        {up.error ? <p className="mt-3 text-sm text-danger">{up.error.message}</p> : null}
        {up.isSuccess ? <p className="mt-3 text-sm text-success">Resume analyzed and saved.</p> : null}
      </Card>

      {q.isPending ? <Skeleton className="h-40 w-full" /> : null}
      {q.error ? <ErrorBox message={q.error.message} onRetry={() => q.refetch()} /> : null}
      {q.data && !q.data.resume ? <Card><p className="text-sm text-muted">No resume saved yet. Upload one above.</p></Card> : null}
      {q.data?.resume ? <Card><h2 className="mb-3 font-medium">Current resume</h2><DataView data={q.data.resume} /></Card> : null}
    </div>
  );
}
