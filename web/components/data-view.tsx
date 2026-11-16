"use client";

import ReactMarkdown from "react-markdown";

function label(k: string) {
  return k.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
}

export function DataView({ data, depth = 0 }: { data: unknown; depth?: number }) {
  if (data === null || data === undefined || data === "") return <span className="text-muted">-</span>;
  if (typeof data === "string")
    return (
      <div className="space-y-2 text-sm leading-relaxed [&_ol]:list-decimal [&_ol]:pl-5 [&_ul]:list-disc [&_ul]:pl-5">
        <ReactMarkdown>{data}</ReactMarkdown>
      </div>
    );
  if (typeof data === "number" || typeof data === "boolean") return <span className="text-sm">{String(data)}</span>;
  if (depth > 5) return <span className="text-sm">{JSON.stringify(data)}</span>;
  if (Array.isArray(data)) {
    if (data.length === 0) return <span className="text-muted">-</span>;
    return (
      <ul className="list-disc space-y-1 pl-5 text-sm">
        {data.map((x, i) => (
          <li key={i}><DataView data={x} depth={depth + 1} /></li>
        ))}
      </ul>
    );
  }
  return (
    <dl className="space-y-2 text-sm">
      {Object.entries(data as Record<string, unknown>).map(([k, v]) => (
        <div key={k}>
          <dt className="text-xs font-medium uppercase tracking-wide text-muted">{label(k)}</dt>
          <dd className="mt-0.5"><DataView data={v} depth={depth + 1} /></dd>
        </div>
      ))}
    </dl>
  );
}
