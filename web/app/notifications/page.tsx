"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, EmptyState, ErrorBox, PageTitle, Skeleton } from "@/components/ui";

type Item = { id: number; kind: string; title: string; message: string; is_read: boolean; created_at: string | null };

export default function Notifications() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["notifications"], queryFn: () => api<{ unread: number; items: Item[] }>("/api/notifications?limit=100") });

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["notifications"] });
    qc.invalidateQueries({ queryKey: ["notif-count"] });
    qc.invalidateQueries({ queryKey: ["dashboard"] });
  };
  const readAll = useMutation({ mutationFn: () => api("/api/notifications/read-all", { method: "POST" }), onSuccess: refresh });
  const readOne = useMutation({ mutationFn: (id: number) => api("/api/notifications/" + id + "/read", { method: "POST" }), onSuccess: refresh });

  if (q.isPending) return <div><PageTitle title="Notifications" /><div className="space-y-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-16" />)}</div></div>;
  if (q.error) return <ErrorBox message={q.error.message} onRetry={() => q.refetch()} />;

  const items = q.data.items;
  return (
    <div>
      <PageTitle title="Notifications" subtitle="Job alerts, status updates and reminders." />
      <div className="mb-4 flex items-center justify-between">
        <p className="text-sm text-muted">{q.data.unread} unread</p>
        {q.data.unread > 0 ? (
          <button onClick={() => readAll.mutate()} disabled={readAll.isPending} className="rounded-lg border border-border px-3 py-1.5 text-sm hover:bg-border/40 disabled:opacity-60">
            Mark all read
          </button>
        ) : null}
      </div>
      {readAll.error || readOne.error ? <div className="mb-3"><ErrorBox message="Could not update notifications. Try again." /></div> : null}
      {items.length === 0 ? (
        <EmptyState title="No notifications" hint="Job alerts, status updates and reminders will show up here." />
      ) : (
        <div className="space-y-2">
          {items.map((n) => (
            <div key={n.id} className={"rounded-xl border p-4 " + (n.is_read ? "border-border bg-card/50" : "border-primary/50 bg-card")}>
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="font-medium">{n.title}</p>
                  {n.message ? <p className="mt-1 whitespace-pre-wrap break-words text-sm text-muted">{n.message}</p> : null}
                  <p className="mt-2 text-[11px] text-muted">{n.kind}{n.created_at ? " | " + n.created_at.slice(0, 16).replace("T", " ") : ""}</p>
                </div>
                {!n.is_read ? (
                  <button onClick={() => readOne.mutate(n.id)} className="shrink-0 text-xs text-primary-soft hover:underline">Mark read</button>
                ) : null}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
