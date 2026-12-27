// Which cards fall on the home screen: one for each message that was copied while it is open. When many
// come at once, three fall one after another and a last one says how many more there were.

export const MOST = 3;

export type Falling = {
  /** The count so far; undefined until it is known, because what was copied before does not fall. */
  seen?: number;
  /** The cards in the air: the number of the message, and its place among those that came with it. */
  cards: { id: number; place: number }[];
  more: number;
};

export const nothingFalls: Falling = { cards: [], more: 0 };

/** The count is now `copied`. */
export function arrive(now: Falling, copied: number): Falling {
  const news = now.seen === undefined ? 0 : Math.max(copied - now.seen, 0);
  const fall = Math.min(news, MOST - now.cards.length);
  const cards = Array.from({ length: fall }, (_, place) => ({ id: copied - news + place + 1, place }));
  return { seen: copied, cards: [...now.cards, ...cards], more: now.more + news - fall };
}

export const land = (now: Falling, id: number): Falling => ({ ...now, cards: now.cards.filter((c) => c.id !== id) });
