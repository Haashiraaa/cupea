import { expect, test } from "vitest";

import { ago, latestBirthday } from "./dates";

const at = (text: string) => new Date(text);

test.each([
  ["2026-12-27T12:00", "2008-12-27"],
  ["2027-03-01T12:00", "2009-03-01"],
  ["2028-02-29T12:00", "2010-02-28"], // 2010 has no 29 February
])("on %s the youngest was born %s", (today, birthday) => {
  expect(latestBirthday(at(today))).toBe(birthday);
});

test.each([
  ["2026-12-27T11:59:30", "just now"],
  ["2026-12-27T11:55", "5 min ago"],
  ["2026-12-27T09:00", "3 h ago"],
  ["2026-12-26T09:00", "yesterday"],
  ["2026-12-24T09:00", "3 days ago"],
  ["2026-12-27T12:00:20", "just now"], // the server's clock is a little ahead
])("%s is %s", (then, said) => {
  expect(ago(at(then), at("2026-12-27T12:00"))).toBe(said);
});
