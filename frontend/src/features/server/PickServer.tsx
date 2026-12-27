// The first screen of the Android app: which Cupea server to use. Everybody runs their own.

import { useMutation } from "@tanstack/react-query";

import type { Health } from "@/api/types";
import { session, keepServer } from "@/app/session";
import { Button, Field, Form, Problem, Sheet } from "@/components/ui";
import { serverAddress } from "@/lib/address";

const WAIT = 10_000;

/** Asks the address itself, before it is kept: a typing mistake should show now. */
async function find(typed: string): Promise<string> {
  const address = serverAddress(typed);
  if (!address) throw new Error("That is not an address. It looks like cupea.example.com");
  const health = await fetch(`${address}/api/health`, { signal: AbortSignal.timeout(WAIT) })
    .then((answer) => answer.json() as Promise<Partial<Health>>)
    .catch(() => null);
  if (health?.status !== "ok" || health.sign_up_open === undefined) throw new Error("There is no Cupea at that address. Check the spelling and your connection.");
  return address;
}

export function PickServer({ done }: { done: () => void }) {
  const send = useMutation({
    mutationFn: async ({ server }: Record<"server", string>) => keepServer(await find(server)),
    onSuccess: done,
  });
  return (
    <Sheet title="Your server" back={session.server ? "/" : undefined}>
      <Form<"server"> onSend={(values) => send.mutate(values)} foot={
        <>
          <Problem error={send.error} />
          <Button type="submit" busy={send.isPending}>Continue</Button>
        </>
      }>
        <Field label="Address" name="server" inputMode="url" autoComplete="off" autoCapitalize="none" spellCheck={false}
          defaultValue={session.server.replace("https://", "")} placeholder="cupea.example.com" hint="Where Cupea runs. Ask whoever set it up." />
      </Form>
    </Sheet>
  );
}
