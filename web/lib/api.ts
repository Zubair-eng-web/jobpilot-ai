export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let msg = "Request failed (" + res.status + ")";
    try {
      const body = await res.json();
      if (body && body.detail) msg = String(body.detail);
    } catch {}
    throw new ApiError(msg, res.status);
  }
  return res.json() as Promise<T>;
}
