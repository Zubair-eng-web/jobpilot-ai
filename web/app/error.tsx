"use client";

import { useEffect } from "react";

export default function GlobalError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);
  return (
    <div className="grid min-h-[60vh] place-items-center p-6 text-center">
      <div className="max-w-md">
        <p className="text-lg font-semibold">This page crashed</p>
        <p className="mt-2 text-sm text-muted">{error.message || "Unexpected error."} Your data is safe; nothing was sent or applied.</p>
        <div className="mt-5 flex justify-center gap-3">
          <button onClick={() => reset()} className="rounded-lg bg-primary px-4 py-2 text-sm text-white hover:opacity-90">Try again</button>
          <a href="/" className="rounded-lg border border-border px-4 py-2 text-sm hover:bg-border/40">Dashboard</a>
        </div>
      </div>
    </div>
  );
}
