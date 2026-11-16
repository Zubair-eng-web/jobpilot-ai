"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, Plane, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit() {
    if (!password) {
      setError("Enter your password.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await api("/api/auth/login", { method: "POST", body: JSON.stringify({ password }) });
      router.replace("/");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid min-h-screen place-items-center p-6">
      <div className="w-full max-w-sm rounded-2xl border border-border bg-card p-7">
        <div className="mb-6 flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-primary text-white"><Plane size={20} /></div>
          <div>
            <p className="font-semibold">JobPilot AI</p>
            <p className="text-xs text-muted">Sign in to continue</p>
          </div>
        </div>
        <label className="mb-1 block text-xs text-muted" htmlFor="pw">Password</label>
        <div className="relative">
          <input
            id="pw"
            type={show ? "text" : "password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") submit(); }}
            className="w-full rounded-lg border border-border bg-bg py-2.5 pl-3 pr-10 text-sm outline-none focus:border-primary"
            autoFocus
          />
          <button type="button" onClick={() => setShow(!show)} className="absolute right-2 top-1/2 -translate-y-1/2 text-muted" aria-label="Toggle password visibility">
            {show ? <EyeOff size={16} /> : <Eye size={16} />}
          </button>
        </div>
        {error ? <p className="mt-3 text-sm text-danger">{error}</p> : null}
        <button onClick={submit} disabled={busy} className="mt-5 w-full rounded-lg bg-primary py-2.5 text-sm font-medium text-white hover:opacity-90 disabled:opacity-60">
          {busy ? "Signing in..." : "Sign in"}
        </button>
        <p className="mt-5 flex items-center gap-2 text-xs text-muted">
          <ShieldCheck size={14} /> Session cookie is HttpOnly. Nothing is submitted without your approval.
        </p>
      </div>
    </div>
  );
}
