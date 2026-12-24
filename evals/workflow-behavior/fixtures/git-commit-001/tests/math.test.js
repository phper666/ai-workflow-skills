'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { add } = require('../src/math');

test('adds numbers', () => {
  assert.equal(add(2, 3), 5);
});
