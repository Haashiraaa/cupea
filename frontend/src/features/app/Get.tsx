// How to put Cupea on a phone: /get leads here. No account is needed to see it.

import { Button, Sheet } from "@/components/ui";

const isApple = /iPhone|iPad/.test(navigator.userAgent);
const isAndroid = /Android/.test(navigator.userAgent);

const ANDROID = [
  "Tap Download, then open the file.",
  "Your phone asks once whether your browser may install apps. Allow it.",
  `Open Cupea. At the bottom it should say ${location.host}. If not, tap it and type that.`,
];
const APPLE = ["Open this page in Safari.", "Tap Share, then Add to Home Screen.", "Open Cupea from your Home Screen."];

export function Get() {
  return (
    <Sheet title="Get the app" back="/">
      <div className="flex flex-1 flex-col justify-between gap-8">
        <div className="flex flex-col gap-8">
          {!isApple && !isAndroid && (
            <p className="text-lg leading-7">On your phone, open <strong className="break-words">{location.host}/get</strong></p>
          )}
          {!isApple && <Steps title="Android" steps={ANDROID} />}
          {!isAndroid && <Steps title="iPhone" steps={APPLE} />}
        </div>
        {!isApple && <Button onClick={() => location.assign("/cupea.apk")}>Download for Android</Button>}
      </div>
    </Sheet>
  );
}

function Steps({ title, steps }: { title: string; steps: string[] }) {
  return (
    <section>
      <h2 className="mb-3 text-xl font-bold">{title}</h2>
      <ol className="flex flex-col gap-4">
        {steps.map((step, i) => (
          <li key={step} className="flex gap-4 text-lg leading-7">
            <span aria-hidden className="flex size-8 flex-none items-center justify-center rounded-full bg-blue text-base font-bold">{i + 1}</span>
            <span className="min-w-0 break-words">{step}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
