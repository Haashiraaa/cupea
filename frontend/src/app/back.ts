// Android's back button: the screen before this one, or out of the app from the first screen.

import { App } from "@capacitor/app";

import { inApp } from "./session";

export function followBackButton(): void {
  if (!inApp) return;
  void App.addListener("backButton", () => {
    const first = ["", "#/"].includes(location.hash);
    if (!first) history.back();
    else void App.minimizeApp();
  });
}
