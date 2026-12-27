import { useMutation, useQuery } from "@tanstack/react-query";

import { api } from "@/api/http";
import { healthQuery, signedIn } from "@/api/queries";
import type { SignedIn } from "@/api/types";
import { BotSheet, Button, Field, Form, Problem, TextLink } from "@/components/ui";
import { goInstead } from "@/lib/nav";

export function LogIn() {
  const open = useQuery(healthQuery).data?.sign_up_open;
  const send = useMutation({
    mutationFn: (values: Record<"login" | "password", string>) => api<SignedIn>("POST", "/auth/login", values),
    onSuccess: async (answer) => {
      await signedIn(answer);
      goInstead("/");
    },
  });
  return (
    <BotSheet title="Log in" back="/" tall>
      <Form<"login" | "password"> onSend={(values) => send.mutate({ ...values, login: values.login.trim() })} foot={
        <>
          <Problem error={send.error} />
          <Button type="submit" busy={send.isPending}>Log in</Button>
          {open && <p className="text-center text-mist">New here? <TextLink to="/sign-up">Create account</TextLink></p>}
        </>
      }>
        <Field label="Email or username" name="login" autoComplete="username" autoCapitalize="none" spellCheck={false} />
        <Field label="Password" name="password" type="password" autoComplete="current-password" />
      </Form>
    </BotSheet>
  );
}
