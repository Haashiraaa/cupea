import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { api } from "@/api/http";
import { healthQuery, signedOut, telegramQuery } from "@/api/queries";
import type { User } from "@/api/types";
import { Button, Problem, Sheet, TextLink } from "@/components/ui";
import { goInstead } from "@/lib/nav";

export function Account({ user }: { user: User }) {
  const version = useQuery(healthQuery).data?.version;
  const logOut = useMutation({
    mutationFn: () => api("POST", "/auth/logout"),
    onSuccess: () => {
      signedOut();
      goInstead("/");
    },
  });
  return (
    <Sheet title={`${user.first_name} ${user.last_name}`} back="/">
      <div className="flex flex-1 flex-col">
        <Row name="Email" value={user.email} />
        <Row name="Username" value={user.username} />
        <TelegramRow />
        <Row name="Password" value="Hidden"><TextLink to="/password">Change</TextLink></Row>
      </div>
      <div className="mt-8 flex flex-col gap-4">
        <Problem error={logOut.error} />
        <Button look="outline" busy={logOut.isPending} onClick={() => logOut.mutate()}>Log out</Button>
        <a href="#/delete" className="flex h-12 items-center justify-center text-mist underline underline-offset-4">Delete account</a>
        {version && <p className="text-center text-[15px] text-mist">Cupea {version}</p>}
      </div>
    </Sheet>
  );
}

function TelegramRow() {
  const cache = useQueryClient();
  const connected = useQuery(telegramQuery).data?.connected;
  const disconnect = useMutation({
    mutationFn: () => api("DELETE", "/telegram"),
    // also when it failed: copying was stopped before Telegram was asked
    onSettled: () => {
      cache.removeQueries({ queryKey: ["channels"] });
      return Promise.all([cache.invalidateQueries(telegramQuery), cache.invalidateQueries({ queryKey: ["route"] })]);
    },
  });
  const said = disconnect.isPending ? "Disconnecting…" : connected === undefined ? "…" : connected ? "Connected" : "Not connected";
  return (
    <>
      <Row name="Telegram" value={said}>
        {connected === false && <TextLink to="/telegram">Connect</TextLink>}
        {connected && (
          <button type="button" disabled={disconnect.isPending} onClick={() => disconnect.mutate()} className="font-bold underline underline-offset-4">
            Disconnect
          </button>
        )}
      </Row>
      <Problem error={disconnect.error} />
    </>
  );
}

function Row({ name, value, children }: { name: string; value: string; children?: ReactNode }) {
  return (
    <div className="flex min-h-19 items-center justify-between gap-4 border-b border-field py-3">
      <div className="min-w-0">
        <p className="text-[15px] text-mist">{name}</p>
        <p className="truncate text-lg font-bold">{value}</p>
      </div>
      {children}
    </div>
  );
}
