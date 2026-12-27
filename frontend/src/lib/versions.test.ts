import { expect, test } from "vitest";

import { isNewer } from "./versions";

test.each([
  ["0.9.0", "0.8.0", true],
  ["0.10.0", "0.9.9", true],
  ["1.0.0", "0.99.99", true],
  ["0.8.0", "0.8.0", false],
  ["0.8.0", "0.8.1", false], // the server is behind the app
  ["1.0.0", "2.0.0", false],
  ["unknown", "0.8.0", false],
])("%s is newer than %s: %s", (there, here, newer) => {
  expect(isNewer(there, here)).toBe(newer);
});
