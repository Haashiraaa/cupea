/** What somebody types as their server, made into "https://name". null: it cannot be one. */
export function serverAddress(typed: string): string | null {
  const text = typed.trim();
  if (/^http:/i.test(text)) return null; // logins only travel encrypted
  try {
    const url = new URL(/^https:/i.test(text) ? text : `https://${text}`);
    return url.hostname.includes(".") && !url.username ? url.origin : null;
  } catch {
    return null;
  }
}
