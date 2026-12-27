import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { api } from "@/api/http";
import { routeQuery } from "@/api/queries";
import type { Picked, Route } from "@/api/types";
import { Letter } from "@/components/Letter";
import { DownIcon, UserIcon } from "@/components/icons";
import { Update } from "@/features/app/Update";
import { ago } from "@/lib/dates";
import type { Path } from "@/lib/nav";

import { withDraft, type Draft } from "./draft";

const LOOK_EVERY = 3000;

export function Home({ draft }: { draft: Draft }) {
  const cache = useQueryClient();
  const route = useQuery({ ...routeQuery, refetchInterval: LOOK_EVERY });
  const turn = useMutation({
    mutationFn: (on: boolean) => api<Route>("POST", on ? "/route/start" : "/route/stop"),
    onMutate: () => cache.cancelQueries(routeQuery), // an older answer must not undo what was tapped
    onSuccess: (now) => cache.setQueryData(routeQuery.queryKey, now),
  });
  const { sources, destination } = withDraft(route.data, draft);
  const on = route.data?.enabled ?? false;
  const fresh = useFresh(route.data?.last_copied_at);
  const problem = turn.error ?? route.error;
  return (
    <main className="flex min-h-dvh flex-col">
      <section className="relative flex flex-1 basis-0 flex-col bg-blue pt-[env(safe-area-inset-top)]">
        <div className="mx-auto flex w-full max-w-120 flex-1 flex-col">
          <div className="flex items-center justify-end gap-2 px-5 pt-5">
            <Update />
            <a href="#/account" aria-label="Account" className="flex size-12 items-center justify-center rounded-full"><UserIcon /></a>
          </div>
          <Side to="/from" label="From" channels={sources} missing="Pick channels" tone="text-sky" className="pt-2 pb-14" />
        </div>
        <div className="pointer-events-none absolute inset-x-0 -bottom-10 z-10 mx-auto flex max-w-120 justify-end px-8">
          <div className={`relative size-20 ${route.data?.state === "copying" ? "listens" : ""}`}>
            {fresh && <div key={fresh} aria-hidden className="card-falls absolute inset-0 flex items-center justify-center"><Letter /></div>}
            <button type="button" aria-label={on ? "Stop copying" : "Start copying"} disabled={!route.data || turn.isPending} onClick={() => turn.mutate(!on)}
              className={`pointer-events-auto relative flex size-20 items-center justify-center overflow-hidden rounded-full border-4 transition enabled:active:scale-90 ${arrowLook(on, !!route.data)}`}>
              <span className={route.data?.state === "copying" ? "animate-fall" : ""}><DownIcon /></span>
            </button>
          </div>
        </div>
      </section>
      <section className="flex flex-1 basis-0 flex-col bg-night">
        <div className="mx-auto flex w-full max-w-120 flex-1 flex-col">
          <Side key={fresh} to="/to" label="To" channels={destination && [destination]} missing="Pick your channel" tone="text-mist" className={`pt-14 pb-4 ${fresh ? "got-one" : ""}`} />
          <div role="status" className="min-h-14 px-8 pb-[calc(2.5rem+env(safe-area-inset-bottom))] leading-6 text-mist">
            {problem ? <span className="text-warn">{problem.message}</span> : route.data && <Status route={route.data} />}
          </div>
        </div>
      </section>
    </main>
  );
}

/** When the newest message was copied, but only once one was copied while this screen is open. */
function useFresh(last: string | null | undefined): string | undefined {
  const [opened, setOpened] = useState<string | null>();
  if (opened === undefined && last !== undefined) setOpened(last);
  return last && opened !== undefined && last !== opened ? last : undefined;
}

const arrowLook = (on: boolean, ready: boolean) => {
  if (!ready) return "border-line bg-night text-line";
  return on ? "border-white bg-white text-blue" : "border-white bg-night text-white";
};

type SideProps = { to: Path; label: string; channels?: Picked[]; missing: string; tone: string; className: string };

function Side({ to, label, channels, missing, tone, className }: SideProps) {
  const many = (channels?.length ?? 0) > 3;
  const shown = many ? channels?.slice(0, 2) : channels;
  return (
    <a href={`#${to}`} className={`flex flex-1 flex-col justify-center gap-2 px-8 ${className}`}>
      <span className={`text-lg ${tone}`}>{label}</span>
      {shown?.map((c) => <span key={c.id} className="line-clamp-2 text-4xl leading-11 font-bold tracking-tight break-words">{c.title}</span>)}
      {many && <span className={`text-xl ${tone}`}>and {channels!.length - 2} more</span>}
      {!channels && <span className={`text-4xl leading-11 font-bold tracking-tight ${tone}`}>{missing}</span>}
    </a>
  );
}

function Status({ route }: { route: Route }) {
  const last = route.last_copied_at && `Last message ${ago(new Date(route.last_copied_at), new Date())}.`;
  const why = route.note && <span className="text-warn">{sentence(route.note)}</span>;
  switch (route.state) {
    case "stopped": return <>Stopped. Tap the arrow to start.</>;
    case "starting": return <>Starting…</>;
    case "copying": return <>Copying. {last ?? "Waiting for the next message."}</>;
    case "retrying": return <>{why} Trying again by itself.</>;
    case "failed": return <>{why} Tap the arrow to {route.enabled ? "stop" : "try again"}.</>;
    case "offline": return <span className="text-warn">The server is not copying right now. If this stays, ask whoever runs it.</span>;
  }
}

const sentence = (text: string) => (/[.!?]$/.test(text) ? text : `${text}.`);
