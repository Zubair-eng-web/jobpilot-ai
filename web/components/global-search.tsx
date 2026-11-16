"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Search, CornerDownLeft } from "lucide-react";
import { api } from "@/lib/api";
import type { Job } from "@/lib/types";
import JobDetail from "@/components/job-detail";

const PAGES = [
  { href: "/", name: "Dashboard", kw: "home overview" },
  { href: "/assistant", name: "AI Assistant", kw: "chat bot ask" },
  { href: "/resume", name: "Resume Analyzer", kw: "cv skills upload" },
  { href: "/jobs", name: "Find Jobs", kw: "search discover" },
  { href: "/matching", name: "Job Matching", kw: "score match" },
  { href: "/documents", name: "Documents", kw: "cover letter pdf tailored" },
  { href: "/tracker", name: "Application Tracker", kw: "applied status board" },
  { href: "/approvals", name: "Approval Center", kw: "approve token send" },
  { href: "/interviews", name: "Interviews & Follow-ups", kw: "prep followup" },
  { href: "/notifications", name: "Notifications", kw: "alerts unread" },
  { href: "/github", name: "GitHub Assistant", kw: "repo trending" },
  { href: "/automation", name: "Automation Center", kw: "scheduler flags" },
  { href: "/analytics", name: "Analytics & Reports", kw: "charts stats" },
  { href: "/profile", name: "My Profile", kw: "answers bank" },
  { href: "/settings", name: "Settings", kw: "api key panel" },
  { href: "/help", name: "Help & Support", kw: "guide faq" },
];

type Hit = { key: string; label: string; sub: string; href?: string; jobId?: number };

function toJobs(d: unknown): Job[] {
  if (Array.isArray(d)) return d as Job[];
  if (d && typeof d === "object") {
    const o = d as Record<string, unknown>;
    for (const k of ["items", "jobs", "results"]) {
      if (Array.isArray(o[k])) return o[k] as Job[];
    }
  }
  return [];
}

export default function GlobalSearch() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [idx, setIdx] = useState(0);
  const [jobId, setJobId] = useState<number | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const jobsQ = useQuery({
    queryKey: ["search-jobs"],
    queryFn: () => api<unknown>("/api/jobs"),
    enabled: open,
    staleTime: 60000,
    retry: 0,
  });

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((v) => !v);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (open) {
      setQ("");
      setIdx(0);
      setTimeout(() => inputRef.current?.focus(), 30);
    }
  }, [open]);

  const hits = useMemo<Hit[]>(() => {
    const s = q.trim().toLowerCase();
    const pages: Hit[] = PAGES.filter((p) => !s || (p.name + " " + p.kw).toLowerCase().includes(s))
      .slice(0, s ? 6 : 8)
      .map((p) => ({ key: "p" + p.href, label: p.name, sub: "Page", href: p.href }));
    if (!s) return pages;
    const jobs: Hit[] = toJobs(jobsQ.data)
      .filter((j) => (String(j.title) + " " + String(j.company) + " " + String(j.location)).toLowerCase().includes(s))
      .slice(0, 8)
      .map((j) => ({
        key: "j" + j.id,
        label: String(j.title),
        sub: "Job | " + String(j.company ?? "") + (j.location ? " | " + j.location : ""),
        jobId: j.id,
      }));
    return [...pages, ...jobs];
  }, [q, jobsQ.data]);

  function choose(h: Hit | undefined) {
    if (!h) return;
    setOpen(false);
    if (h.href) router.push(h.href === "/" ? "/" : h.href + "/");
    else if (h.jobId) setJobId(h.jobId);
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Escape") setOpen(false);
    else if (e.key === "ArrowDown") { e.preventDefault(); setIdx((i) => Math.min(i + 1, hits.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setIdx((i) => Math.max(i - 1, 0)); }
    else if (e.key === "Enter") { e.preventDefault(); choose(hits[idx]); }
  }

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        aria-label="Search"
        className="flex h-9 items-center gap-2 rounded-lg border border-border px-2.5 text-sm text-muted hover:bg-border/50 sm:min-w-52"
      >
        <Search size={16} />
        <span className="hidden sm:inline">Search</span>
        <kbd className="ml-auto hidden rounded border border-border px-1.5 text-[10px] sm:inline">Ctrl K</kbd>
      </button>

      {open ? (
        <div className="fixed inset-0 z-[60] flex items-start justify-center p-3 pt-16 sm:pt-24">
          <div className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
          <div className="relative w-full max-w-lg overflow-hidden rounded-xl border border-border bg-card shadow-2xl">
            <div className="flex items-center gap-2 border-b border-border px-4">
              <Search size={16} className="text-muted" />
              <input
                ref={inputRef}
                value={q}
                onChange={(e) => { setQ(e.target.value); setIdx(0); }}
                onKeyDown={onKeyDown}
                placeholder="Search pages and jobs..."
                className="h-12 w-full bg-transparent text-sm outline-none"
              />
            </div>
            <ul className="max-h-80 overflow-y-auto p-2">
              {hits.length === 0 ? (
                <li className="px-3 py-6 text-center text-sm text-muted">
                  {jobsQ.isPending && q ? "Searching..." : "No results for \u201C" + q + "\u201D."}
                </li>
              ) : (
                hits.map((h, i) => (
                  <li key={h.key}>
                    <button
                      onMouseEnter={() => setIdx(i)}
                      onClick={() => choose(h)}
                      className={"flex w-full items-center justify-between gap-3 rounded-lg px-3 py-2 text-left text-sm " + (i === idx ? "bg-primary/15" : "")}
                    >
                      <span className="min-w-0">
                        <span className="block truncate">{h.label}</span>
                        <span className="block truncate text-xs text-muted">{h.sub}</span>
                      </span>
                      {i === idx ? <CornerDownLeft size={14} className="shrink-0 text-muted" /> : null}
                    </button>
                  </li>
                ))
              )}
            </ul>
            {jobsQ.error && q ? (
              <p className="border-t border-border px-4 py-2 text-xs text-danger">Jobs could not be loaded, only pages are searched.</p>
            ) : null}
          </div>
        </div>
      ) : null}

      {jobId !== null ? <JobDetail id={jobId} onClose={() => setJobId(null)} /> : null}
    </>
  );
}
