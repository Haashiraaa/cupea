import { useMutation } from "@tanstack/react-query";

import { api } from "@/api/http";
import { signedOut } from "@/api/queries";
import { Button, Field, Form, Problem, Sheet } from "@/components/ui";
import { goInstead } from "@/lib/nav";

export function DeleteAccount() {
  const send = useMutation({
    mutationFn: (values: Record<"password", string>) => api("POST", "/auth/delete", values),
    onSuccess: () => {
      signedOut();
      goInstead("/");
    },
  });
  return (
    <Sheet title="Delete account" back="/account">
      <Form<"password"> onSend={(values) => send.mutate(values)} foot={
        <>
          <Problem error={send.error} />
          <Button type="submit" look="danger" busy={send.isPending}>Delete my account</Button>
        </>
      }>
        <p className="text-lg leading-7">Copying stops, Telegram is disconnected and your details are deleted. This cannot be undone.</p>
        <Field label="Password" name="password" type="password" autoComplete="current-password" />
      </Form>
    </Sheet>
  );
}
