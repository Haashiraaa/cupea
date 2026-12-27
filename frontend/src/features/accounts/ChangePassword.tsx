import { useMutation } from "@tanstack/react-query";

import { api } from "@/api/http";
import type { SignedIn, User } from "@/api/types";
import { keepToken } from "@/app/session";
import { Button, Field, fieldProblems, Form, Problem, Sheet } from "@/components/ui";
import { goInstead } from "@/lib/nav";

export function ChangePassword({ user }: { user: User }) {
  const send = useMutation({
    mutationFn: (values: Record<"current_password" | "new_password", string>) => api<SignedIn>("POST", "/auth/password", values),
    // every older login has ended, this one's too
    onSuccess: async ({ access_token }) => {
      await keepToken(access_token);
      goInstead("/account");
    },
  });
  return (
    <Sheet title="Change password" back="/account">
      <Form<"current_password" | "new_password"> onSend={({ current_password, new_password }) => send.mutate({ current_password, new_password })} foot={
        <>
          <p className="text-mist">You will be logged out everywhere else.</p>
          <Problem error={send.error} />
          <Button type="submit" busy={send.isPending}>Change password</Button>
        </>
      }>
        {/* tells a password manager whose password this is */}
        <input type="text" name="username" autoComplete="username" value={user.username} readOnly hidden />
        <Field label="Current password" name="current_password" type="password" autoComplete="current-password" />
        <Field label="New password" name="new_password" type="password" autoComplete="new-password" minLength={8} maxLength={128}
          hint="At least 8 characters." problem={fieldProblems(send.error).new_password} />
      </Form>
    </Sheet>
  );
}
