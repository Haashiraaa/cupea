import { useQuery } from "@tanstack/react-query";

import { healthQuery } from "@/api/queries";
import { inApp, session } from "@/app/session";
import { Bot } from "@/components/Bot";
import { Letter } from "@/components/Letter";
import name from "@/components/name.svg";
import { LinkButton } from "@/components/ui";
import { Update } from "@/features/app/Update";

export function Welcome() {
  const open = useQuery(healthQuery).data?.sign_up_open;
  return (
    <main className="relative flex min-h-dvh flex-col overflow-x-clip bg-blue">
      <div className="absolute top-[calc(1.25rem+env(safe-area-inset-top))] right-5"><Update /></div>
      <div className="relative mt-[calc(1rem+env(safe-area-inset-top))] flex min-h-32 flex-1 basis-0 justify-center">
        <div className="bot-in absolute bottom-[-9%] aspect-[300/366] h-[min(100%,24rem)]">
          <Bot className="h-full" />
          <div aria-hidden className="absolute inset-x-0 top-[61%] flex justify-center"><Letter className="letter" /></div>
        </div>
      </div>
      <div className="relative bg-night">
        <div className="mx-auto flex max-w-120 flex-col gap-3 px-8 pt-[clamp(1.25rem,5dvh,3.5rem)] pb-[calc(0.75rem+env(safe-area-inset-bottom))]">
          <h1><img src={name} alt="Cupea" className="-ml-1 h-[clamp(3.5rem,9dvh,5rem)]" /></h1>
          <p className="mb-[clamp(0.5rem,2dvh,1.5rem)] text-lg leading-7 text-mist">New messages from the channels you follow, copied into your own.</p>
          {open && <LinkButton to="/sign-up">Create account</LinkButton>}
          <LinkButton to="/log-in" look={open ? "outline" : "solid"}>Log in</LinkButton>
          <a href={inApp ? "#/server" : "#/get"} className="flex h-12 items-center justify-center text-[15px] text-mist">
            {inApp ? session.server.replace("https://", "") : "Get the app for your phone"}
          </a>
        </div>
      </div>
    </main>
  );
}
