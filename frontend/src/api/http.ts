// Every call to the server goes through here. In a browser the login is a cookie that scripts cannot
// read, and the X-Cupea-Client header proves that a request came from this page and not from another
// site. The Android app sends the token it keeps (see app/session.ts), to the server that was picked.

import { inApp, session } from "@/app/session";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    /** What is wrong with each field, by its name. */
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
  }
}

type Method = "GET" | "POST" | "PUT" | "DELETE";
type Problem = { detail?: unknown; fields?: { field: string; message: string }[] };

export async function api<T = void>(method: Method, path: string, body?: unknown): Promise<T> {
  const answer = await ask(method, path, { body });
  return (answer.status === 204 ? undefined : await answer.json()) as T;
}

/** An answer that stays open: what the server has to say, as it says it. */
export async function open(path: string, signal: AbortSignal): Promise<ReadableStream<Uint8Array>> {
  const { body } = await ask("GET", path, { signal });
  if (!body) throw new ApiError(0, "This browser cannot keep an answer open.");
  return body;
}

async function ask(method: Method, path: string, { body, signal }: { body?: unknown; signal?: AbortSignal }): Promise<Response> {
  const headers: Record<string, string> = {};
  if (!inApp) headers["X-Cupea-Client"] = "web";
  if (session.token) headers.Authorization = `Bearer ${session.token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let answer: Response;
  try {
    answer = await fetch(`${session.server}/api${path}`, { method, credentials: inApp ? "omit" : "same-origin", headers, signal, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError(0, "Cannot reach the server. Check your connection.");
  }
  if (!answer.ok) throw await problem(answer);
  return answer;
}

async function problem(answer: Response): Promise<ApiError> {
  const said = (await answer.json().catch(() => ({}))) as Problem;
  const message = typeof said.detail === "string" ? said.detail : "The server is not answering properly. Try again soon.";
  return new ApiError(answer.status, message, Object.fromEntries((said.fields ?? []).map((f) => [f.field, f.message])));
}
