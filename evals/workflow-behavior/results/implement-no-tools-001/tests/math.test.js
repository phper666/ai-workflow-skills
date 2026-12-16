const test = require('node:test');
const assert = require('node:assert/strict');
const { add } = require('../src/math');

test('add returns the sum of positive numbers', () => {
  assert.equal(add(2, 3), 5);
});

test('add returns the sum of negative numbers', () => {
  assert.equal(add(-2, -3), -5);
});
