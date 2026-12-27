import { expect, test } from "vitest";

import { serverAddress } from "./address";

test.each([
  ["cupea.example.com", "https://cupea.example.com"],
  [" https://Cupea.example.com/api/health ", "https://cupea.example.com"],
  ["cupea.example.com:8443", "https://cupea.example.com:8443"],
])("%s is a server", (typed, address) => {
  expect(serverAddress(typed)).toBe(address);
});

test.each(["", "cupea", "http://cupea.example.com", "me@cupea.example.com", "a b.com"])("%s is not", (typed) => {
  expect(serverAddress(typed)).toBeNull();
});
