// Which screen is open lives in the address after "#", so the phone's back button works and the
// server only ever has one page to serve.

import { useSyncExternalStore } from "react";

export type Path = "/" | "/sign-up" | "/log-in" | "/from" | "/to" | "/telegram" | "/account" | "/password" | "/delete" | "/server" | "/get";

const read = () => location.hash.slice(1) || "/";

export function usePath(): string {
  return useSyncExternalStore((changed) => {
    addEventListener("hashchange", changed);
    return () => removeEventListener("hashchange", changed);
  }, read);
}

export const go = (path: Path) => void (location.hash = path);

/** Goes there without leaving the present screen in the history: for a finished step. */
export const goInstead = (path: Path) => location.replace(`#${path}`);
