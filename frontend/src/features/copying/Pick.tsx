import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { api, ApiError } from "@/api/http";
import { channelsQuery, routeQuery } from "@/api/queries";
import type { Channel, Picked, Route } from "@/api/types";
import { CheckIcon, FindIcon, LockIcon } from "@/components/icons";
import { Button, LinkButton, Problem, Sheet } from "@/components/ui";
import { goInstead } from "@/lib/nav";

import { withDraft, type Draft } from "./draft";

const MOST = 20; // the server takes no more
const SEARCH_FROM = 8;

type Props = { draft: Draft; setDraft: (draft: Draft) => void };

/** Saves as soon as both sides are known, and otherwise goes on to the missing one. */
function usePick({ draft, setDraft }: Props) {
  const cache = useQueryClient();
  const route = useQuery(routeQuery);
  const save = useMutation({
    mutationFn: ({ sources, destination }: Required<Draft>) =>
      api<Route>("PUT", "/route", { sources: sources.map((c) => c.id), destination: destination.id }),
    onSuccess: (saved) => {
      cache.setQueryData(routeQuery.queryKey, saved);
      setDraft({});
      goInstead("/");
    },
  });
  const pick = (part: Draft) => {
    const { sources, destination } = withDraft(route.data, { ...draft, ...part });
    if (sources && destination) return save.mutate({ sources, destination });
    setDraft({ ...draft, ...part });
    goInstead(sources ? "/to" : "/from");
  };
  return { chosen: withDraft(route.data, draft), ready: !route.isPending, pick, save };
}

export function PickFrom(props: Props) {
  const { chosen, ready, pick, save } = usePick(props);
  const [changed, setChanged] = useState<Picked[]>();
  const channels = useQuery(channelsQuery).data ?? [];
  // one that was locked or left since then cannot be used any more
  const usable = new Set(channels.filter((c) => !c.protected).map((c) => c.id));
  const picked = (changed ?? chosen.sources ?? []).filter((c) => usable.has(c.id));
  const has = (c: Picked) => picked.some((p) => p.id === c.id);
  return (
    <Sheet title="Copy from" back="/">
      <List of={(c) => c} locked={(c) => c.protected} has={has} empty="Your Telegram account is in no channels yet."
        tap={(c) => setChanged(has(c) ? picked.filter((p) => p.id !== c.id) : [...picked, c])} />
      <Foot error={save.error}>
        {picked.length > MOST && <p className="text-warn">Pick {MOST} at most.</p>}
        <Button busy={save.isPending} disabled={!ready || !picked.length || picked.length > MOST} onClick={() => pick({ sources: picked })}>
          {picked.length === 0 ? "Pick a channel" : picked.length === 1 ? "Use 1 channel" : `Use ${picked.length} channels`}
        </Button>
      </Foot>
    </Sheet>
  );
}

export function PickTo(props: Props) {
  const { chosen, ready, pick, save } = usePick(props);
  const [changed, setChanged] = useState<Picked>();
  const picked = changed ?? chosen.destination;
  return (
    <Sheet title="Copy to" back="/">
      <List of={(c) => (c.can_post ? c : null)} has={(c) => c.id === picked?.id} tap={setChanged}
        empty="You need a channel that you may post in. Make one in Telegram, then come back." />
      <Foot error={save.error}>
        <Button busy={save.isPending} disabled={!ready || !picked} onClick={() => picked && pick({ destination: picked })}>
          {picked ? "Use this channel" : "Pick a channel"}
        </Button>
      </Foot>
    </Sheet>
  );
}

function Foot({ error, children }: { error: Error | null; children: React.ReactNode }) {
  return <div className="sticky bottom-0 -mx-2 mt-auto flex flex-col gap-3 bg-night px-2 pt-5 pb-2"><Problem error={error} />{children}</div>;
}

type ListProps = {
  of: (channel: Channel) => Channel | null; // null: leave it out
  locked?: (channel: Channel) => boolean;
  has: (channel: Channel) => boolean;
  tap: (channel: Picked) => void;
  empty: string;
};

function List({ of, locked = () => false, has, tap, empty }: ListProps) {
  const channels = useQuery(channelsQuery);
  const [text, setText] = useState("");
  if (channels.isPending) return <p role="status" className="text-mist">Asking Telegram for your channels…</p>;
  if (channels.isError) return <NoList error={channels.error} again={() => void channels.refetch()} />;
  const all = channels.data.filter((c) => of(c));
  if (!all.length) return <p className="text-lg leading-7 text-mist">{empty}</p>;
  const found = all.filter((c) => c.title.toLowerCase().includes(text.trim().toLowerCase()));
  return (
    <>
      {all.length > SEARCH_FROM && (
        <label className="mb-4 flex h-13 flex-none items-center gap-3 rounded-full bg-field px-5 text-mist focus-within:outline-3 focus-within:outline-eye">
          <FindIcon />
          <input type="search" value={text} onChange={(e) => setText(e.target.value)} aria-label="Search your channels" placeholder="Search"
            className="min-w-0 flex-1 bg-transparent text-[17px] text-white outline-none placeholder:text-mist" />
        </label>
      )}
      <ul className="-mx-5 flex flex-col gap-1.5">
        {found.map((c, i) => <li key={c.id} className="row-in" style={{ animationDelay: `${Math.min(i, 10) * 40}ms` }}><Row channel={c} locked={locked(c)} on={has(c)} tap={() => tap({ id: c.id, title: c.title })} /></li>)}
      </ul>
      {!found.length && <p className="text-mist">No channel by that name.</p>}
    </>
  );
}

function Row({ channel, locked, on, tap }: { channel: Channel; locked: boolean; on: boolean; tap: () => void }) {
  const about = locked ? "The owner has turned copying off" : channel.private ? "Private channel" : "Public channel";
  return (
    <button type="button" disabled={locked} aria-pressed={on} onClick={tap}
      className={`flex min-h-18 w-full items-center justify-between gap-4 rounded-[18px] px-5 py-3 text-left transition-colors duration-200 ${on ? "bg-blue" : ""} ${locked ? "text-mist" : ""}`}>
      <span className="flex min-w-0 flex-col gap-0.5">
        <span className="text-[19px] font-bold break-words">{channel.title}</span>
        <span className={`text-[15px] ${on ? "text-sky" : "text-mist"}`}>{about}</span>
      </span>
      {on && <span className="pop"><CheckIcon /></span>}
      {locked && <LockIcon />}
    </button>
  );
}

function NoList({ error, again }: { error: Error; again: () => void }) {
  const loggedOut = error instanceof ApiError && error.status === 409; // Telegram no longer takes the login
  return (
    <div className="flex flex-col gap-6">
      <Problem error={error} />
      {loggedOut ? <LinkButton look="outline" to="/telegram">Connect Telegram again</LinkButton> : <Button look="outline" onClick={again}>Try again</Button>}
    </div>
  );
}
