"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, ErrorBox, PageTitle, Skeleton } from "@/components/ui";

type Data = { exists: boolean; profile: Record<string, unknown>; missing: unknown[] };

export default function ProfilePage() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["profile"], queryFn: () => api<Data>("/api/profile") });
  const [text, setText] = useState("");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    if (q.data) setText(JSON.stringify(q.data.profile, null, 2));
  }, [q.data]);

  const tpl = useMutation({
    mutationFn: () => api<Data>("/api/profile/template", { method: "POST" }),
    onSuccess: (d) => { qc.setQueryData(["profile"], d); setMsg({ ok: true, text: "Template created. Fill in your real answers." }); },
    onError: (e) => setMsg({ ok: false, text: e.message }),
  });

  const save = useMutation({
    mutationFn: async () => {
      let parsed: unknown;
      try { parsed = JSON.parse(text); } catch { throw new Error("This is not valid JSON. Check commas and quotes."); }
      return api<Data>("/api/profile", { method: "PUT", body: JSON.stringify(parsed) });
    },
    onSuccess: (d) => { qc.setQueryData(["profile"], d); setMsg({ ok: true, text: "Profile saved." }); },
    onError: (e) => setMsg({ ok: false, text: e.message }),
  });

  return (
    <div>
      <PageTitle title="My Profile" subtitle="Your answer bank (data/profile.json). The form filler uses only what is written here and never guesses." />
      {q.isPending ? <Skeleton className="h-40 w-full" /> : null}
      {q.error ? <ErrorBox message={q.error.message} onRetry={() => q.refetch()} /> : null}
      {q.data ? (
        <>
          {!q.data.exists ? (
            <Card className="mb-4">
              <p className="text-sm text-muted">No profile file yet.</p>
              <button onClick={() => tpl.mutate()} disabled={tpl.isPending} className="mt-3 rounded-lg bg-primary px-4 py-2 text-sm text-white hover:opacity-90 disabled:opacity-50">
                Create template
              </button>
            </Card>
          ) : null}
          {q.data.missing.length > 0 ? (
            <Card className="mb-4">
              <p className="text-sm font-medium">Fields still missing</p>
              <p className="mt-1 text-sm text-muted">{q.data.missing.map((m) => String(m)).join(", ")}</p>
            </Card>
          ) : null}
          <Card>
            <p className="mb-2 text-xs text-muted">
              Edit as JSON. Do not store passwords, CNIC, passport or bank details here: the form filler never fills them, and this file must stay private.
            </p>
            <textarea value={text} onChange={(e) => setText(e.target.value)} spellCheck={false} rows={22}
              className="w-full rounded-lg border border-border bg-card p-3 font-mono text-xs" />
            <div className="mt-3 flex items-center gap-3">
              <button onClick={() => save.mutate()} disabled={save.isPending || !text.trim()}
                className="rounded-lg bg-primary px-4 py-2 text-sm text-white hover:opacity-90 disabled:opacity-50">
                {save.isPending ? "Saving..." : "Save profile"}
              </button>
              {msg ? <span className={"text-sm " + (msg.ok ? "text-success" : "text-danger")}>{msg.text}</span> : null}
            </div>
          </Card>
        </>
      ) : null}
    </div>
  );
}
