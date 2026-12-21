const test = require("node:test");
const assert = require("node:assert/strict");
const { applyDiscount } = require("../src/discount");

test("fixed discount subtracts value", () => {
  assert.equal(applyDiscount(100, { type: "FIXED", value: 20 }), 80);
});
