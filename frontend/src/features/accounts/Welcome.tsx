import { useQuery } from "@tanstack/react-query";

import { healthQuery } from "@/api/queries";
import { inApp, session } from "@/app/session";
import { Bot } from "@/components/Bot";
import name from "@/components/name.svg";
import { LinkButton, TextLink } from "@/components/ui";

export function Welcome() {
  const open = useQuery(healthQuery).data?.sign_up_open;
  return (
    <main className="flex min-h-dvh flex-col bg-blue">
      <div className="flex flex-1 items-end justify-center pt-[calc(3rem+env(safe-area-inset-top))]">
        <Bot className="-mb-8 h-[min(38dvh,20rem)]" />
      </div>
      <div className="bg-night">
        <div className="mx-auto flex max-w-120 flex-col gap-4 px-8 pt-16 pb-[calc(2.5rem+env(safe-area-inset-bottom))]">
          <h1><img src={name} alt="Cupea" className="-ml-1 h-20" /></h1>
          <p className="mb-6 text-xl leading-8 text-mist">New messages from the channels you follow, copied into your own.</p>
          {open && <LinkButton to="/sign-up">Create account</LinkButton>}
          <LinkButton to="/log-in" look={open ? "outline" : "solid"}>Log in</LinkButton>
          {inApp && (
            <p className="text-center text-[15px] text-mist">
              {session.server.replace("https://", "")} · <TextLink to="/server">Change</TextLink>
            </p>
          )}
        </div>
      </div>
    </main>
  );
}
