// The Android app only: which server it talks to, and its login token. Both are kept encrypted with a
// key that Android guards. In a browser both stay empty: the server is where the page came from, and
// the login is a cookie.

import { SecureStorage } from "@aparajita/capacitor-secure-storage";
import { Capacitor } from "@capacitor/core";

export const inApp = Capacitor.isNativePlatform();

export const session = { server: "", token: "" };

/** Before the first screen. What cannot be read (a phone restored from a backup) counts as nothing. */
export async function openSession(): Promise<void> {
  if (!inApp) return;
  const read = (name: string) => SecureStorage.getItem(name).catch(() => null);
  session.server = (await read("server")) ?? "";
  session.token = (await read("token")) ?? "";
}

export const keepToken = (token: string) => keep("token", token);

/** A token must never go to another server than the one that gave it. */
export async function keepServer(server: string): Promise<void> {
  if (server !== session.server) await keepToken("");
  await keep("server", server);
}

async function keep(name: "server" | "token", value: string): Promise<void> {
  if (!inApp) return;
  session[name] = value;
  await (value ? SecureStorage.setItem(name, value) : SecureStorage.removeItem(name));
}
