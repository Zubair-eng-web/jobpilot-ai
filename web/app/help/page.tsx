import { Card, PageTitle } from "@/components/ui";

const SAFETY = [
  "Auto-apply, email apply, autopilot and follow-up sending are OFF by default (.env switches).",
  "Real submits need a one-time approval you press in the Approval Center. Chat can only preview.",
  "Indeed, LinkedIn, Glassdoor, Rozee, Mustakbil, Wellfound and Remotive are discovery only. You apply yourself.",
  "CAPTCHA and OTP are never bypassed. The agent stops and asks you.",
  "The form filler never guesses and never fills CNIC, passport, bank or password fields.",
  "Tailored resumes and cover letters use only facts from your real resume. Review every file.",
  "Match scores are estimates, not hiring decisions.",
];

const TIPS: [string, string][] = [
  ["Start the API", "uvicorn app.api.main:app --port 8000 (from the project root)"],
  ["Start the UI", "cd web, then npm run dev, open http://localhost:3000"],
  ["Scheduler", "python -m app.scheduler (keep the terminal open)"],
  ["Career-page worker", "python -m app.worker (PC only, browser visible)"],
  ["Chrome button server", "python -m app.clip_server"],
  ["Quick health check", "python -m tests.health_check"],
  ["All safe tests", "python -m tests.run_all_tests"],
];

export default function HelpPage() {
  return (
    <div>
      <PageTitle title="Help & Support" subtitle="How JobPilot AI is meant to be used, and the rules it follows." />
      <Card className="mb-4">
        <h2 className="mb-3 font-medium">Safety rules</h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm">{SAFETY.map((s) => <li key={s}>{s}</li>)}</ul>
      </Card>
      <Card className="mb-4">
        <h2 className="mb-3 font-medium">Commands</h2>
        <dl className="space-y-2 text-sm">
          {TIPS.map(([k, v]) => (
            <div key={k}><dt className="text-xs font-medium uppercase tracking-wide text-muted">{k}</dt><dd className="mt-0.5 font-mono text-xs">{v}</dd></div>
          ))}
        </dl>
      </Card>
      <Card>
        <h2 className="mb-3 font-medium">Where things are</h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm">
          <li>Resume, Documents and Interviews: career pages in the sidebar. Nothing is sent from them.</li>
          <li>Real apply or follow-up send: Approval Center, after switching the matching flag in .env on deliberately.</li>
          <li>Flags, integration tests, schedule and audit log: Automation Center.</li>
          <li>API keys: Settings (needs APP_PASSWORD and SECRETS_KEY).</li>
        </ul>
      </Card>
    </div>
  );
}
