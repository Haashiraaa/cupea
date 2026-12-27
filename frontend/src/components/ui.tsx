// The small parts every screen is made of.

import { useId, useState, type ComponentProps, type ReactNode, type SyntheticEvent } from "react";

import { ApiError } from "@/api/http";
import type { Path } from "@/lib/nav";

import { PeekingBot } from "./Bot";
import { BackIcon } from "./icons";

const PILL = "flex h-15 w-full flex-none items-center justify-center rounded-full px-6 text-lg font-bold transition enabled:active:scale-97 disabled:opacity-50";
const LOOKS = {
  solid: "bg-white text-night hover:opacity-90",
  outline: "border border-line text-white hover:bg-field",
  danger: "bg-warn text-night hover:opacity-90",
};

type Look = { look?: keyof typeof LOOKS };

export function Button({ look = "solid", busy, children, ...rest }: ComponentProps<"button"> & Look & { busy?: boolean }) {
  return (
    <button type="button" {...rest} disabled={busy || rest.disabled} className={`${PILL} ${LOOKS[look]}`}>
      {busy ? "One moment…" : children}
    </button>
  );
}

export function LinkButton({ look = "solid", to, children }: Look & { to: Path; children: ReactNode }) {
  return <a href={`#${to}`} className={`${PILL} ${LOOKS[look]}`}>{children}</a>;
}

export function TextLink({ to, children }: { to: Path; children: ReactNode }) {
  return <a href={`#${to}`} className="font-bold text-white underline underline-offset-4">{children}</a>;
}

const LONG = 22; // letters until the bot looks all the way to the right

/** The look of every screen but home: a blue top with the title, and a dark sheet over it. */
export function Sheet({ title, back, children }: { title: string; back?: Path; children: ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col bg-blue pt-[env(safe-area-inset-top)]">
      <header className="mx-auto flex w-full max-w-120 flex-col gap-2 px-3 pt-5 pb-6">
        <div className="h-12">{back && <Back to={back} />}</div>
        <h1 className="title-in px-5 text-4xl font-bold tracking-tight">{title}</h1>
      </header>
      <main className="sheet-in flex flex-1 flex-col rounded-t-4xl bg-night">
        <div className="mx-auto flex w-full max-w-120 flex-1 flex-col px-8 pt-8 pb-[calc(2.5rem+env(safe-area-inset-bottom))]">{children}</div>
      </main>
    </div>
  );
}

/**
 * A sheet with the bot looking over its edge. The top stays where it is and only the sheet scrolls, so
 * the bot is there while the keyboard is up. `tall` gives it more room, where the screen has it.
 */
export function BotSheet({ title, back, tall, children }: { title: string; back?: Path; tall?: boolean; children: ReactNode }) {
  const [{ hides, at }, setEyes] = useState({ hides: false, at: 0.5 });
  const watch = ({ target }: SyntheticEvent) => {
    if (target instanceof HTMLInputElement) setEyes({ hides: target.type === "password", at: Math.min(target.value.length / LONG, 1) });
  };
  return (
    <div className="flex h-dvh flex-col bg-blue pt-[env(safe-area-inset-top)]" onFocus={watch} onInput={watch} onBlur={() => setEyes({ hides: false, at: 0.5 })}>
      <header className={`mx-auto flex w-full max-w-120 flex-none items-end px-3 ${tall ? "h-22 roomy:h-38" : "h-22"}`}>
        <div className={`flex h-full flex-none ${tall ? "items-center roomy:flex-col roomy:items-start roomy:justify-between roomy:pt-4 roomy:pb-5" : "items-center"}`}>
          {back ? <Back to={back} /> : <span className="w-5" />}
          <h1 className={`title-in text-[1.75rem] font-bold tracking-tight ${tall ? "roomy:px-5 roomy:text-4xl" : ""}`}>{title}</h1>
        </div>
        <div className={`relative z-10 mr-2 ml-auto min-w-0 ${tall ? "w-24 roomy:w-40" : "w-24"}`}><PeekingBot hides={hides} at={at} /></div>
      </header>
      <main className="sheet-in min-h-0 flex-1 scroll-py-10 overflow-y-auto rounded-t-4xl bg-night">
        <div className="mx-auto flex min-h-full w-full max-w-120 flex-col px-8 pt-6 pb-[calc(1.25rem+env(safe-area-inset-bottom))]">{children}</div>
      </main>
    </div>
  );
}

const Back = ({ to }: { to: Path }) => (
  <a href={`#${to}`} aria-label="Back" className="flex size-12 flex-none items-center justify-center rounded-full"><BackIcon /></a>
);

type FieldProps = ComponentProps<"input"> & { label: string; name: string; problem?: string; hint?: string };

export function Field({ label, problem, hint, type = "text", ...rest }: FieldProps) {
  const id = useId();
  const [shown, setShown] = useState(false);
  const secret = type === "password";
  const said = problem ?? hint;
  return (
    <div className="flex min-w-0 flex-col gap-2 group-data-dense/form:gap-1">
      <label htmlFor={id} className="text-mist group-data-dense/form:text-[15px] group-data-dense/form:leading-5">{label}</label>
      <div className="relative">
        <input id={id} required {...rest} type={secret && shown ? "text" : type} aria-invalid={!!problem}
          aria-describedby={said ? `${id}-said` : undefined}
          className={`h-14 w-full min-w-0 group-data-dense/form:h-12 appearance-none rounded-2xl border bg-field px-4.5 text-[17px] placeholder:text-mist/70 ${problem ? "border-warn" : "border-line"} ${secret ? "pr-18" : ""}`} />
        {secret && (
          <button type="button" onClick={() => setShown(!shown)} aria-label={`${shown ? "Hide" : "Show"} ${label.toLowerCase()}`}
            className="absolute inset-y-0 right-1 rounded-2xl px-3 text-[15px] font-bold text-mist">
            {shown ? "Hide" : "Show"}
          </button>
        )}
      </div>
      {said && <p id={`${id}-said`} className={`text-[15px] ${problem ? "text-warn" : "text-mist"}`}>{said}</p>}
    </div>
  );
}

/** What went wrong with the whole request. Fields say what is wrong with themselves. */
export function Problem({ error }: { error: Error | null }) {
  if (!error || Object.keys(fieldProblems(error)).length > 0) return null;
  return <p role="alert" className="shake text-warn">{error.message}</p>;
}

export const fieldProblems = (error: Error | null): Record<string, string> => (error instanceof ApiError ? error.fields : {});

type FormProps<K extends string> = { onSend: (values: Record<K, string>) => void; children: ReactNode; foot: ReactNode; dense?: boolean };

/** Fields at the top, the button at the bottom of the screen. `dense` is for many fields, so that they fit a phone. */
export function Form<K extends string>({ onSend, children, foot, dense }: FormProps<K>) {
  return (
    <form data-dense={dense || undefined} className="group/form flex flex-1 flex-col justify-between gap-8 data-dense:gap-4" onSubmit={(event) => {
      event.preventDefault();
      onSend(Object.fromEntries(new FormData(event.currentTarget)) as Record<K, string>);
    }}>
      <div className="flex flex-col gap-5 group-data-dense/form:gap-3">{children}</div>
      <div className="flex flex-col gap-4 group-data-dense/form:gap-2.5">{foot}</div>
    </form>
  );
}
