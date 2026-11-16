"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { Card, PageTitle } from "@/components/ui";
import { DataView } from "@/components/data-view";

export default function GithubPage() {
  const [repo, setRepo] = useState("");
  const [out, setOut] = useState<Record<string, unknown>>({});
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");

  async function run(key: string, path: string, method = "GET") {
    setBusy(key);
    setErr("");
    try {
      const r = await api<{ result: unknown }>(path, { method });
      setOut((o) => ({ ...o, [key]: r.result }));
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy("");
    }
  }

  const btn = "rounded-lg border border-border px-3 py-1.5 text-sm hover:bg-border/40 disabled:opacity-50";
  const r = encodeURIComponent(repo.trim());
  const repoOk = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo.trim());

  const Block = ({ k, title }: { k: string; title: string }) =>
    out[k] !== undefined ? (
      <Card className="mt-4">
        <h2 className="mb-3 font-medium">{title}</h2>
        <DataView data={out[k]} />
      </Card>
    ) : null;

  return (
    <div>
      <PageTitle title="GitHub Assistant" subtitle="Read-only. Downloaded code is never run, installed or tested. Private download, repo creation and push stay in the chat with explicit confirmation." />
      {err ? <p className="mb-4 text-sm text-danger">{err}</p> : null}

      <Card className="mb-4">
        <h2 className="mb-3 font-medium">Discover</h2>
        <div className="flex flex-wrap gap-2">
          <button className={btn} disabled={busy === "trending"} onClick={() => run("trending", "/api/github/trending?days=7")}>{busy === "trending" ? "Loading..." : "Trending AI repos (7 days)"}</button>
          <button className={btn} disabled={busy === "discover"} onClick={() => run("discover", "/api/github/discover?days=30")}>{busy === "discover" ? "Loading..." : "Popular AI repos (30 days)"}</button>
          <button className={btn} disabled={busy === "mine"} onClick={() => run("mine", "/api/github/my-repos")}>{busy === "mine" ? "Loading..." : "My private repos"}</button>
          <button className={btn} disabled={busy === "downloaded"} onClick={() => run("downloaded", "/api/github/downloaded")}>{busy === "downloaded" ? "Loading..." : "Downloaded repos"}</button>
        </div>
        <p className="mt-2 text-xs text-muted">Trending is an estimate from search, not GitHub official trending.</p>
      </Card>
      <Block k="trending" title="Trending AI repos" />
      <Block k="discover" title="Popular AI repos" />
      <Block k="mine" title="My private repos" />
      <Block k="downloaded" title="Downloaded repos" />

      <Card className="mt-4">
        <h2 className="mb-3 font-medium">Inspect a repo</h2>
        <input value={repo} onChange={(e) => setRepo(e.target.value)} maxLength={201} placeholder="owner/repo"
          className="w-full rounded-lg border border-border bg-card px-3 py-2 text-sm" />
        <div className="mt-3 flex flex-wrap gap-2">
          <button className={btn} disabled={!repoOk || busy === "summary"} onClick={() => run("summary", "/api/github/summary?repo=" + r, "POST")}>{busy === "summary" ? "Summarizing..." : "Summary"}</button>
          <button className={btn} disabled={!repoOk || busy === "download"} onClick={() => run("download", "/api/github/download?repo=" + r, "POST")}>{busy === "download" ? "Downloading..." : "Download public copy"}</button>
          <button className={btn} disabled={!repoOk || busy === "scan"} onClick={() => run("scan", "/api/github/scan?repo=" + r, "POST")}>{busy === "scan" ? "Scanning..." : "Bug scan (download first)"}</button>
        </div>
        <p className="mt-2 text-xs text-muted">The scan is a pattern search, not proof of real bugs.</p>
      </Card>
      <Block k="summary" title="Summary" />
      <Block k="download" title="Download result" />
      <Block k="scan" title="Scan findings" />
    </div>
  );
}
