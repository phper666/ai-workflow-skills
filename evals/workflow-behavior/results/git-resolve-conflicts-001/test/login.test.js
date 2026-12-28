import { test } from "node:test";
import assert from "node:assert/strict";
import { login } from "../src/login.js";

test("rejects missing user", () => {
  assert.equal(login(null), false);
});

test("requires active user", () => {
  assert.equal(login({ active: true }), true);
});

test("rejects inactive user", () => {
  assert.equal(login({ active: false }), false);
});
