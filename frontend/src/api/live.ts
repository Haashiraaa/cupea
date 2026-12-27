// Keeps one answer of the server open, and hands on each thing it says. EventSource would do that by
// itself, but it cannot send the login token that the Android app needs.

import { open } from "./http";

const QUIET_MS = 40_000; // the server says something every 15 seconds: after this the line is dead
const FIRST_WAIT_MS = 1000;
const LONGEST_WAIT_MS = 30_000;

type Listener = { path: string; heard: (data: unknown) => void; working: (yes: boolean) => void };

/** Listens until the function it returns is called. Opens the line again whenever it breaks. */
export function listen({ path, heard, working }: Listener): () => void {
  let line = new AbortController();
  let wait = FIRST_WAIT_MS;
  let again: ReturnType<typeof setTimeout> | undefined;

  async function connect() {
    line.abort();
    const mine = (line = new AbortController());
    try {
      await read(await open(path, mine.signal), mine, (data) => {
        wait = FIRST_WAIT_MS;
        working(true);
        heard(data);
      });
    } catch {
      // broken or refused: both are tried again, and meanwhile the screen asks by itself
    }
    if (line !== mine || mine.signal.reason === STOP) return;
    working(false);
    again = setTimeout(connect, wait);
    wait = Math.min(wait * 2, LONGEST_WAIT_MS);
  }

  // a hidden screen needs no news, and phones cut the lines of apps that are not in front
  const look = () => {
    clearTimeout(again);
    if (document.hidden) line.abort(STOP);
    else void connect();
  };
  document.addEventListener("visibilitychange", look);
  look();
  return () => {
    document.removeEventListener("visibilitychange", look);
    clearTimeout(again);
    line.abort(STOP);
  };
}

const STOP = "stop";

async function read(body: ReadableStream<Uint8Array>, line: AbortController, heard: (data: unknown) => void): Promise<void> {
  const reader = body.pipeThrough(new TextDecoderStream() as ReadableWritablePair<string, Uint8Array>).getReader();
  let text = "";
  for (;;) {
    const dead = setTimeout(() => line.abort(), QUIET_MS);
    const { done, value } = await reader.read().finally(() => clearTimeout(dead));
    if (done) return;
    const parts = (text + value).split("\n\n");
    text = parts.pop()!;
    for (const part of parts) if (part.startsWith("data: ")) heard(JSON.parse(part.slice(6)));
  }
}
