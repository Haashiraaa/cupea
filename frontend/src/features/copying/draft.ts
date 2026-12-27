// The API saves From and To together. Until both are picked, the first one waits here.

import type { Picked, Route } from "@/api/types";

export type Draft = { sources?: Picked[]; destination?: Picked };

/** What to show, and what to save: the new picks over the saved ones. */
export const withDraft = (route: Route | null | undefined, draft: Draft): Draft => ({
  sources: draft.sources ?? route?.sources,
  destination: draft.destination ?? route?.destination,
});
