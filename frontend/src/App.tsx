// Which screen to show: first an account, then Telegram, then copying.

import { useQuery } from "@tanstack/react-query";
import { useEffect, useState, type ReactNode } from "react";

import { client, meQuery, telegramQuery } from "@/api/queries";
import type { User } from "@/api/types";
import { inApp, session } from "@/app/session";
import { Bot } from "@/components/Bot";
import { Button, TextLink } from "@/components/ui";
import { Account } from "@/features/accounts/Account";
import { ChangePassword } from "@/features/accounts/ChangePassword";
import { DeleteAccount } from "@/features/accounts/DeleteAccount";
import { LogIn } from "@/features/accounts/LogIn";
import { SignUp } from "@/features/accounts/SignUp";
import { Welcome } from "@/features/accounts/Welcome";
import { Get } from "@/features/app/Get";
import type { Draft } from "@/features/copying/draft";
import { Home } from "@/features/copying/Home";
import { PickFrom, PickTo } from "@/features/copying/Pick";
import { PickServer } from "@/features/server/PickServer";
import { Connect } from "@/features/telegram/Connect";
import { goInstead, usePath } from "@/lib/nav";

export function App() {
  const path = usePath();
  useEffect(() => {
    scrollTo(0, 0); // newer browsers answer with a promise, which an effect must not return
  }, [path]);

  const [server, setServer] = useState(session.server);
  if (inApp && (!server || path === "/server")) {
    return <PickServer done={() => {
      client.clear();
      setServer(session.server);
      goInstead("/");
    }} />;
  }
  if (path === "/get" && !inApp) return <Get />;
  return <Screens path={path} />;
}

function Screens({ path }: { path: string }) {
  const me = useQuery(meQuery);
  if (me.isPending) return <Waiting />;
  if (me.isError) return <Trouble error={me.error} again={() => void me.refetch()} />;
  if (me.data) return <SignedIn user={me.data} path={path} />;
  if (path === "/sign-up") return <SignUp />;
  if (path === "/log-in") return <LogIn />;
  return <Welcome />;
}

function SignedIn({ user, path }: { user: User; path: string }) {
  const telegram = useQuery(telegramQuery);
  const [draft, setDraft] = useState<Draft>({});

  const always: Record<string, ReactNode> = {
    "/account": <Account user={user} />,
    "/password": <ChangePassword user={user} />,
    "/delete": <DeleteAccount />,
  };
  if (always[path]) return always[path];
  if (telegram.isPending) return <Waiting />;
  if (telegram.isError) return <Trouble error={telegram.error} again={() => void telegram.refetch()} />;
  if (!telegram.data.connected) return <Connect first />;
  if (path === "/telegram") return <Connect />;
  if (path === "/from") return <PickFrom draft={draft} setDraft={setDraft} />;
  if (path === "/to") return <PickTo draft={draft} setDraft={setDraft} />;
  return <Home draft={draft} />;
}

const Waiting = () => <div role="status" aria-label="Loading" className="min-h-dvh bg-night" />;

function Trouble({ error, again }: { error: Error; again: () => void }) {
  return (
    <main className="mx-auto flex min-h-dvh max-w-120 flex-col items-center justify-center gap-8 px-8 text-center">
      <Bot asleep className="h-40" />
      <p role="alert" className="text-lg">{error.message}</p>
      <Button onClick={again}>Try again</Button>
      {inApp && <TextLink to="/server">Use another server</TextLink>}
    </main>
  );
}
