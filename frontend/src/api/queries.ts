// What the screens read from the server, and the one place that knows the names it is kept under.

import { QueryCache, QueryClient, MutationCache, queryOptions } from "@tanstack/react-query";

import { keepToken } from "@/app/session";

import { api, ApiError } from "./http";
import type { Channel, Health, Route, SignedIn, Telegram, User } from "./types";

const isStatus = (error: unknown, status: number) => error instanceof ApiError && error.status === status;

/** For an answer that may simply not exist: that is null here, not an error. */
const orNull = (status: number) => (error: unknown) => {
  if (isStatus(error, status)) return null;
  throw error;
};

export const healthQuery = queryOptions({ queryKey: ["health"], queryFn: () => api<Health>("GET", "/health") });

/** null: nobody is logged in. */
export const meQuery = queryOptions({
  queryKey: ["me"],
  queryFn: () => api<User>("GET", "/auth/me").catch(orNull(401)),
  staleTime: Infinity,
});

export const telegramQuery = queryOptions({
  queryKey: ["telegram"],
  queryFn: () => api<Telegram>("GET", "/telegram"),
});

/** null: From and To were never picked. */
export const routeQuery = queryOptions({
  queryKey: ["route"],
  queryFn: () => api<Route>("GET", "/route").catch(orNull(404)),
});

/** Read from Telegram, and the server limits how often, so a list is good for a minute. */
export const channelsQuery = queryOptions({
  queryKey: ["channels"],
  queryFn: () => api<Channel[]>("GET", "/channels"),
  staleTime: 60_000,
});

/** Forgets everything of whoever was logged in, and shows the way in again. */
export function signedOut(): void {
  void keepToken("");
  client.clear();
  client.setQueryData(meQuery.queryKey, null);
}

export async function signedIn(answer: SignedIn): Promise<void> {
  await keepToken(answer.access_token);
  client.clear();
  client.setQueryData(meQuery.queryKey, answer.user);
}

/** The login can end at any time: it ran out, or the password was changed elsewhere. */
const onError = (error: unknown) => {
  if (isStatus(error, 401)) signedOut();
};

export const client: QueryClient = new QueryClient({
  queryCache: new QueryCache({ onError }),
  mutationCache: new MutationCache({ onError }),
  defaultOptions: {
    queries: {
      // only a server that cannot be reached is worth another try; a refusal stays a refusal
      retry: (count, error) => count < 2 && error instanceof ApiError && (error.status === 0 || error.status > 502),
    },
  },
});
