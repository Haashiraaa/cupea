// Connecting Telegram: the API details, then the code, then the two-step password if there is one.

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { api } from "@/api/http";
import { telegramQuery } from "@/api/queries";
import type { Telegram } from "@/api/types";
import { BotSheet, Button, Field, fieldProblems, Form, Problem, Sheet } from "@/components/ui";
import { goInstead } from "@/lib/nav";

type Step = "details" | "code" | "password";

export function Connect({ first = false }: { first?: boolean }) {
  const cache = useQueryClient();
  const [step, setStep] = useState<Step>("details");
  const answered = (answer: Telegram) => {
    if (answer.password_needed) return setStep("password");
    cache.removeQueries({ queryKey: ["channels"] });
    cache.setQueryData(telegramQuery.queryKey, answer);
    goInstead("/");
  };
  const back = first ? "/account" : "/";
  if (step === "details") return <Details back={back} next={() => setStep("code")} />;
  const again = () => setStep("details");
  return step === "code" ? <Code answered={answered} again={again} /> : <TwoStep answered={answered} again={again} />;
}

function Details({ back, next }: { back: "/account" | "/"; next: () => void }) {
  const send = useMutation({
    mutationFn: (v: Record<"api_id" | "api_hash" | "phone", string>) =>
      api("POST", "/telegram/code", { api_id: Number(v.api_id), api_hash: v.api_hash.trim(), phone: v.phone.trim() }),
    onSuccess: next,
  });
  const wrong = fieldProblems(send.error);
  return (
    <Sheet title="Connect Telegram" back={back}>
      <Form<"api_id" | "api_hash" | "phone"> onSend={(values) => send.mutate(values)} foot={
        <>
          <Problem error={send.error} />
          <Button type="submit" busy={send.isPending}>Send code</Button>
        </>
      }>
        <Field label="API ID" name="api_id" inputMode="numeric" pattern="\s*[0-9]+\s*" title="Numbers only" autoComplete="off" placeholder="12345678" problem={wrong.api_id} />
        <Field label="API hash" name="api_hash" type="password" autoComplete="off" placeholder="Paste it here" problem={wrong.api_hash} />
        <Field label="Phone number" name="phone" type="tel" autoComplete="tel" placeholder="+234 801 234 5678" hint="With the country code." problem={wrong.phone} />
        <p className="leading-6 text-mist">
          Get your API ID and hash from{" "}
          <a href="https://my.telegram.org" target="_blank" rel="noreferrer" className="text-white underline underline-offset-4">my.telegram.org</a>.
          Telegram then sends you a login code.
        </p>
      </Form>
    </Sheet>
  );
}

type StepProps = { answered: (answer: Telegram) => void; again: () => void };

const StartAgain = ({ again }: { again: () => void }) => (
  <button type="button" onClick={again} className="h-12 text-mist underline underline-offset-4">Start again</button>
);

function Code({ answered, again }: StepProps) {
  const send = useMutation({
    mutationFn: ({ code }: Record<"code", string>) => api<Telegram>("POST", "/telegram/login", { code: code.trim() }),
    onSuccess: answered,
  });
  return (
    <BotSheet title="Enter the code">
      <Form<"code"> onSend={(values) => send.mutate(values)} foot={
        <>
          <Problem error={send.error} />
          <Button type="submit" busy={send.isPending}>Continue</Button>
          <StartAgain again={again} />
        </>
      }>
        <Field label="Code from Telegram" name="code" inputMode="numeric" autoComplete="one-time-code" autoFocus
          hint="It is in your Telegram app, in the chat named Telegram." />
      </Form>
    </BotSheet>
  );
}

function TwoStep({ answered, again }: StepProps) {
  const send = useMutation({
    mutationFn: (values: Record<"password", string>) => api<Telegram>("POST", "/telegram/password", values),
    onSuccess: answered,
  });
  return (
    <Sheet title="Two-step password">
      <Form<"password"> onSend={(values) => send.mutate(values)} foot={
        <>
          <Problem error={send.error} />
          <Button type="submit" busy={send.isPending}>Connect</Button>
          <StartAgain again={again} />
        </>
      }>
        <Field label="Your Telegram password" name="password" type="password" autoComplete="off" autoFocus
          hint="The extra password you set in Telegram. Cupea uses it once and does not keep it." />
      </Form>
    </Sheet>
  );
}
