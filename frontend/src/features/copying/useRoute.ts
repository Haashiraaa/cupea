import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { listen } from "@/api/live";
import { routeQuery } from "@/api/queries";
import type { Route } from "@/api/types";

const ASK_EVERY = 5000;

/** The route, kept up to date by the server. While that does not work, the screen asks by itself. */
export function useRoute() {
  const cache = useQueryClient();
  const [live, setLive] = useState(false);
  useEffect(() => listen({
    path: "/route/live",
    heard: (route) => cache.setQueryData(routeQuery.queryKey, route as Route | null),
    working: setLive,
  }), [cache]);
  return useQuery({ ...routeQuery, refetchInterval: live ? false : ASK_EVERY });
}

/** The time, again and again: "5 min ago" goes on counting while nothing else changes. */
export function useNow(every: number): Date {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), every);
    return () => clearInterval(timer);
  }, [every]);
  return now;
}
