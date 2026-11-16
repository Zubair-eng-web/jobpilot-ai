"use client";

import { useQuery } from "@tanstack/react-query";
import { X, ExternalLink } from "lucide-react";
import { api } from "@/lib/api";
import { JobDetailData, safeUrl, show } from "@/lib/types";
import { ErrorBox, Skeleton } from "@/components/ui";

export default function JobDetail({ id, onClose }: { id: number; onClose: () => void }) {
  const q = useQuery({ queryKey: ["job", id], queryFn: () => api<JobDetailData>("/api/jobs/" + id) });
  const link = q.data ? safeUrl(q.data.url) : null;
  const details = q.data?.match_details;
  const entries: [string, unknown][] = Array.isArray(details)
    ? details.map((v, i) => [String(i + 1), v])
    : Object.entries(details ?? {});

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <aside className="relative h-full w-full max-w-xl overflow-y-auto border-l border-border bg-card p-6">
        <button onClick={onClose} aria-label="Close" className="absolute right-4 top-4 text-muted hover:text-fg">
          <X size={18} />
        </button>
        {q.isPending ? (
          <div className="space-y-3"><Skeleton className="h-7 w-2/3" /><Skeleton className="h-4 w-1/3" /><Skeleton className="h-40" /></div>
        ) : q.error ? (
          <ErrorBox message={q.error.message} onRetry={() => q.refetch()} />
        ) : (
          <div>
            <h2 className="pr-8 text-xl font-semibold">{q.data.title}</h2>
            <p className="mt-1 text-sm text-muted">{q.data.company}{q.data.location ? " | " + q.data.location : ""}{q.data.site ? " | " + q.data.site : ""}</p>
            <div className="mt-3 flex flex-wrap gap-2 text-xs">
              <span className="rounded-md bg-primary/15 px-2 py-0.5 text-primary-soft">Score: {q.data.score ?? "not scored"}</span>
              {q.data.expired ? <span className="rounded-md bg-danger/15 px-2 py-0.5 text-danger">Expired</span> : null}
              {q.data.applications.map((a) => (
                <span key={a.id} className="rounded-md border border-border px-2 py-0.5">Application: {a.status}</span>
              ))}
            </div>
            {link ? (
              <a href={link} target="_blank" rel="noopener noreferrer" className="mt-4 inline-flex items-center gap-2 text-sm text-primary-soft hover:underline">
                Open original posting <ExternalLink size={14} />
              </a>
            ) : (
              <p className="mt-4 text-xs text-muted">No valid link saved for this job.</p>
            )}
            {entries.length > 0 ? (
              <div className="mt-5">
                <p className="mb-2 text-sm font-medium">Match details</p>
                <dl className="space-y-2 text-sm">
                  {entries.map(([k, v]) => (
                    <div key={k}>
                      <dt className="text-xs uppercase tracking-wide text-muted">{k.replace(/_/g, " ")}</dt>
                      <dd className="whitespace-pre-wrap break-words">{show(v)}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            ) : null}
            <div className="mt-5">
              <p className="mb-2 text-sm font-medium">Description</p>
              <p className="whitespace-pre-wrap break-words text-sm text-muted">{q.data.description || "No description saved."}</p>
            </div>
            <p className="mt-6 text-xs text-muted">This panel is read-only. Nothing is applied or sent from here.</p>
          </div>
        )}
      </aside>
    </div>
  );
}
