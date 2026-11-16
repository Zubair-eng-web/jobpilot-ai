"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTheme } from "next-themes";
import {
  LayoutDashboard, Bot, FileText, Search, Target, FileSignature, ListChecks,
  CalendarCheck, Bell, GitBranch, Zap, BarChart3, User, Settings, LifeBuoy,
  Menu, X, Sun, Moon, LogOut, ChevronsLeft, ChevronsRight, Plane, ShieldCheck,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { Skeleton } from "@/components/ui";
import GlobalSearch from "@/components/global-search";

const GROUPS = [
  { label: "Overview", items: [{ href: "/", name: "Dashboard", icon: LayoutDashboard }] },
  {
    label: "AI Career Intelligence",
    items: [
      { href: "/assistant", name: "AI Assistant", icon: Bot },
      { href: "/resume", name: "Resume Analyzer", icon: FileText },
      { href: "/jobs", name: "Find Jobs", icon: Search },
      { href: "/matching", name: "Job Matching", icon: Target },
    ],
  },
  {
    label: "Career & Applications",
    items: [
      { href: "/documents", name: "Documents", icon: FileSignature },
      { href: "/tracker", name: "Application Tracker", icon: ListChecks },
      { href: "/approvals", name: "Approval Center", icon: ShieldCheck },
      { href: "/interviews", name: "Interviews & Follow-ups", icon: CalendarCheck },
    ],
  },
  {
    label: "Monitoring & Automation",
    items: [
      { href: "/notifications", name: "Notifications", icon: Bell },
      { href: "/github", name: "GitHub Assistant", icon: GitBranch },
      { href: "/automation", name: "Automation Center", icon: Zap },
      { href: "/analytics", name: "Analytics & Reports", icon: BarChart3 },
    ],
  },
  {
    label: "Account & System",
    items: [
      { href: "/profile", name: "My Profile", icon: User },
      { href: "/settings", name: "Settings", icon: Settings },
      { href: "/help", name: "Help & Support", icon: LifeBuoy },
    ],
  },
];

type Me = { user: string; login_required: boolean };

function ThemeButton() {
  const { resolvedTheme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  if (!mounted) return <div className="h-9 w-9" />;
  const dark = resolvedTheme === "dark";
  return (
    <button
      aria-label="Toggle theme"
      onClick={() => setTheme(dark ? "light" : "dark")}
      className="grid h-9 w-9 place-items-center rounded-lg border border-border hover:bg-border/50"
    >
      {dark ? <Sun size={17} /> : <Moon size={17} />}
    </button>
  );
}

function ApiStatus() {
  const q = useQuery({ queryKey: ["ping"], queryFn: () => api<{ status: string }>("/api/ping"), refetchInterval: 30000, retry: 0 });
  const ok = q.data?.status === "ok";
  const text = q.isPending ? "Checking API" : ok ? "API connected" : "API offline";
  const color = q.isPending ? "bg-warning" : ok ? "bg-success" : "bg-danger";
  return (
    <div className="hidden items-center gap-2 rounded-lg border border-border px-3 py-1.5 text-xs text-muted sm:flex">
      <span className={"h-2 w-2 rounded-full " + color} />
      {text}
    </div>
  );
}

function Bell_() {
  const q = useQuery({ queryKey: ["notif-count"], queryFn: () => api<{ unread: number }>("/api/notifications?limit=100"), refetchInterval: 60000, retry: 0 });
  const n = q.data?.unread ?? 0;
  return (
    <Link href="/notifications/" className="relative grid h-9 w-9 place-items-center rounded-lg border border-border hover:bg-border/50" aria-label="Notifications">
      <Bell size={17} />
      {n > 0 ? (
        <span className="absolute -right-1 -top-1 grid h-4 min-w-4 place-items-center rounded-full bg-danger px-1 text-[10px] font-semibold text-white">
          {n > 99 ? "99+" : n}
        </span>
      ) : null}
    </Link>
  );
}

export default function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const qc = useQueryClient();
  const [collapsed, setCollapsed] = useState(false);
  const [open, setOpen] = useState(false);
  const isLogin = pathname.startsWith("/login");

  const me = useQuery({
    queryKey: ["me"],
    queryFn: () => api<Me>("/api/auth/me"),
    retry: 0,
    enabled: !isLogin,
  });

  useEffect(() => {
    if (me.error instanceof ApiError && me.error.status === 401) router.replace("/login/");
  }, [me.error, router]);

  useEffect(() => setOpen(false), [pathname]);

  if (isLogin) return <>{children}</>;

  if (me.isPending) {
    return (
      <div className="p-8">
        <Skeleton className="h-8 w-48" />
      </div>
    );
  }
  if (me.error instanceof ApiError && me.error.status === 401) return null;
  if (me.error) {
    return (
      <div className="grid min-h-screen place-items-center p-6 text-center">
        <div>
          <p className="font-medium">Cannot reach the JobPilot API</p>
          <p className="mt-1 text-sm text-muted">Start it with: uvicorn app.api.main:app --port 8000</p>
          <button onClick={() => me.refetch()} className="mt-4 rounded-lg bg-primary px-4 py-2 text-white">Retry</button>
        </div>
      </div>
    );
  }

  async function logout() {
    try { await api("/api/auth/logout", { method: "POST" }); } catch {}
    qc.clear();
    router.replace("/login/");
  }

  const norm = pathname.replace(/\/$/, "") || "/";
  const wide = !collapsed;

  const nav = (
    <nav className="flex-1 overflow-y-auto px-3 py-4">
      {GROUPS.map((g) => (
        <div key={g.label} className="mb-5">
          {wide ? <p className="mb-2 px-2 text-[11px] font-medium uppercase tracking-wider text-muted">{g.label}</p> : null}
          {g.items.map((it) => {
            const active = norm === it.href;
            const Icon = it.icon;
            return (
              <Link
                key={it.href}
                href={it.href === "/" ? "/" : it.href + "/"}
                title={it.name}
                className={
                  "mb-0.5 flex items-center gap-3 rounded-lg px-2.5 py-2 text-sm transition-colors " +
                  (active ? "bg-primary/15 text-primary-soft" : "text-muted hover:bg-border/40 hover:text-fg")
                }
              >
                <Icon size={18} className="shrink-0" />
                {wide ? <span className="truncate">{it.name}</span> : null}
              </Link>
            );
          })}
        </div>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen">
      <aside className={"sticky top-0 hidden h-screen flex-col border-r border-border bg-sidebar md:flex " + (wide ? "w-64" : "w-[72px]")}>
        <div className="flex h-16 items-center gap-2 border-b border-border px-4">
          <div className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-primary text-white"><Plane size={17} /></div>
          {wide ? <span className="font-semibold">JobPilot AI</span> : null}
        </div>
        {nav}
        <button onClick={() => setCollapsed(!collapsed)} className="m-3 flex items-center justify-center gap-2 rounded-lg border border-border py-2 text-xs text-muted hover:bg-border/40">
          {wide ? <><ChevronsLeft size={15} /> Collapse</> : <ChevronsRight size={15} />}
        </button>
      </aside>

      {open ? (
        <div className="fixed inset-0 z-40 md:hidden">
          <div className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
          <aside className="absolute left-0 top-0 flex h-full w-72 flex-col border-r border-border bg-sidebar">
            <div className="flex h-16 items-center justify-between border-b border-border px-4">
              <span className="font-semibold">JobPilot AI</span>
              <button onClick={() => setOpen(false)} aria-label="Close menu"><X size={18} /></button>
            </div>
            {nav}
          </aside>
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-border bg-bg/85 px-4 backdrop-blur md:px-6">
          <button className="md:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
          <div className="relative max-w-md flex-1">
            <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
            <input disabled placeholder="Global search (coming in Phase 9)" className="w-full cursor-not-allowed rounded-lg border border-border bg-card py-2 pl-9 pr-3 text-sm opacity-70" />
          </div>
          <div className="ml-auto flex items-center gap-2">
            <ApiStatus />
            <GlobalSearch />
          <Bell_ />
            <ThemeButton />
            {me.data?.login_required ? (
              <button onClick={logout} className="grid h-9 w-9 place-items-center rounded-lg border border-border hover:bg-border/50" aria-label="Log out" title="Log out">
                <LogOut size={17} />
              </button>
            ) : null}
          </div>
        </header>
        <main className="mx-auto w-full max-w-7xl flex-1 p-4 md:p-8">{children}</main>
      </div>
    </div>
  );
}
