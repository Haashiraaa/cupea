import { expect, test } from "vitest";

import { arrive, land, nothingFalls, type Falling } from "./falling";

const ids = (now: Falling) => now.cards.map((c) => c.id);
const opened = arrive(nothingFalls, 40);

test("what was copied before the screen was opened does not fall", () => {
  expect(opened).toEqual({ seen: 40, cards: [], more: 0 });
});

test("two at once are two cards", () => {
  expect(arrive(opened, 42)).toEqual({ seen: 42, cards: [{ id: 41, place: 0 }, { id: 42, place: 1 }], more: 0 });
});

test("ten at once are three cards and seven more", () => {
  const now = arrive(opened, 50);
  expect([ids(now), now.more]).toEqual([[41, 42, 43], 7]);
});

test("those that come while others fall fill the free places first", () => {
  const two = arrive(opened, 42);
  const five = arrive(two, 45);
  expect([ids(five), five.more]).toEqual([[41, 42, 43], 2]);
  expect(ids(arrive(land(two, 41), 43))).toEqual([42, 43]);
});

test("the same count again, or a smaller one, changes nothing in the air", () => {
  expect(arrive(opened, 40).cards).toEqual([]);
  expect(arrive(opened, 0)).toEqual({ seen: 0, cards: [], more: 0 });
});
