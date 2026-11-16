import Link from "next/link";

export default function NotFound() {
  return (
    <div className="grid min-h-[60vh] place-items-center p-6 text-center">
      <div>
        <p className="text-5xl font-semibold text-primary-soft">404</p>
        <p className="mt-3 font-medium">Page not found</p>
        <p className="mt-1 text-sm text-muted">The page you opened does not exist.</p>
        <Link href="/" className="mt-5 inline-block rounded-lg bg-primary px-4 py-2 text-sm text-white hover:opacity-90">Back to Dashboard</Link>
      </div>
    </div>
  );
}
