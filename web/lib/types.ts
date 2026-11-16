export type Job = {
  id: number;
  title: string;
  company: string;
  location: string;
  site: string;
  score: number | null;
  application_status: string;
  url: string;
  remote: boolean;
  internship: boolean;
  international: boolean;
  expired: boolean;
};

export type JobDetailData = {
  id: number;
  title: string;
  company: string;
  location: string;
  site: string;
  url: string;
  score: number | null;
  description: string;
  match_details: Record<string, unknown> | unknown[];
  expired: boolean;
  applications: { id: number; status: string; updated_at: string | null }[];
};

export type AppRow = {
  id: number;
  job_id: number;
  title: string;
  company: string;
  status: string;
  applied_at: string | null;
  updated_at: string | null;
  notes: string;
};

export function safeUrl(u: string | null | undefined): string | null {
  if (!u) return null;
  return /^https?:\/\//i.test(u) ? u : null;
}

export function show(v: unknown): string {
  if (v === null || v === undefined) return "-";
  if (typeof v === "string") return v;
  if (Array.isArray(v)) return v.map((x) => show(x)).join(", ");
  if (typeof v === "object") return JSON.stringify(v);
  return String(v);
}
