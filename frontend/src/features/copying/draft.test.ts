import { expect, test } from "vitest";

import type { Route } from "@/api/types";

import { withDraft } from "./draft";

const vip = { id: 1, title: "VIP" };
const news = { id: 2, title: "News" };
const mine = { id: 3, title: "Mine" };
const saved: Route = { sources: [vip], destination: mine, enabled: true, state: "copying", note: null, last_copied_at: null, copied: 0 };

test("nothing is picked yet", () => {
  expect(withDraft(null, {})).toEqual({ sources: undefined, destination: undefined });
});

test("changing one side keeps the other", () => {
  expect(withDraft(saved, { sources: [news] })).toEqual({ sources: [news], destination: mine });
});
