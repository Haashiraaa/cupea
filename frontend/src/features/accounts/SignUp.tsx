import { useMutation } from "@tanstack/react-query";

import { api } from "@/api/http";
import { signedIn } from "@/api/queries";
import type { SignedIn } from "@/api/types";
import { Button, Field, fieldProblems, Form, Problem, Sheet, TextLink } from "@/components/ui";
import { latestBirthday } from "@/lib/dates";
import { goInstead } from "@/lib/nav";

type Values = Record<"first_name" | "last_name" | "email" | "username" | "date_of_birth" | "password", string>;

export function SignUp() {
  const send = useMutation({
    mutationFn: (values: Values) => api<SignedIn>("POST", "/auth/register", values),
    onSuccess: async (answer) => {
      await signedIn(answer);
      goInstead("/");
    },
  });
  const wrong = fieldProblems(send.error);
  return (
    <Sheet title="Create account" back="/" bot="small">
      <Form<keyof Values> onSend={(values) => send.mutate(values)} foot={
        <>
          <Problem error={send.error} />
          <Button type="submit" busy={send.isPending}>Create account</Button>
          <p className="text-center text-mist">Already have one? <TextLink to="/log-in">Log in</TextLink></p>
        </>
      }>
        <div className="grid grid-cols-2 gap-4">
          <Field label="First name" name="first_name" autoComplete="given-name" maxLength={60} problem={wrong.first_name} />
          <Field label="Last name" name="last_name" autoComplete="family-name" maxLength={60} problem={wrong.last_name} />
        </div>
        <Field label="Email" name="email" type="email" autoComplete="email" problem={wrong.email && "Check the email address."} />
        <Field label="Username" name="username" autoComplete="username" autoCapitalize="none" spellCheck={false}
          pattern="\s*[A-Za-z0-9_]{3,30}\s*" title="3 to 30 letters, numbers or _" problem={wrong.username} />
        <Field label="Date of birth" name="date_of_birth" type="date" autoComplete="bday" max={latestBirthday(new Date())}
          hint="You must be 18 or older." problem={wrong.date_of_birth} />
        <Field label="Password" name="password" type="password" autoComplete="new-password" minLength={8} maxLength={128}
          hint="At least 8 characters." problem={wrong.password} />
      </Form>
    </Sheet>
  );
}
