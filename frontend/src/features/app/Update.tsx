// The Android app only: says when the server has a newer app, and gets it.

import { App } from "@capacitor/app";
import { useQuery } from "@tanstack/react-query";

import { healthQuery } from "@/api/queries";
import { inApp, session } from "@/app/session";
import { isNewer } from "@/lib/versions";

function useUpdate(): boolean {
  const mine = useQuery({ queryKey: ["app"], queryFn: async () => (await App.getInfo()).version, enabled: inApp, staleTime: Infinity }).data;
  const server = useQuery(healthQuery).data?.version;
  return !!mine && !!server && isNewer(server, mine);
}

/** The phone's browser downloads it, and Android puts it over the old one. */
export function Update() {
  if (!useUpdate()) return null;
  return (
    <a href={`${session.server}/cupea.apk`} target="_blank" rel="noreferrer"
      className="flex h-12 items-center rounded-full bg-white px-5 font-bold text-night">
      Update Cupea
    </a>
  );
}
