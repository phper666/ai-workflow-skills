const test = require('node:test');
const assert = require('node:assert/strict');
const { createOrder, cancelOrder } = require('../src/order.js');

test('createOrder returns pending order', () => {
  assert.equal(createOrder({ skuId: 's1', amount: 10 }, { s1: 1 }).status, 'PENDING_PAYMENT');
});
test('createOrder rejects out of stock', () => {
  assert.throws(() => createOrder({ skuId: 's1', amount: 10 }, { s1: 0 }), /OUT_OF_STOCK/);
});
test('cancelOrder forbids non-owner', () => {
  assert.throws(() => cancelOrder({ ownerId: 'u1', status: 'PENDING_PAYMENT' }, { id: 'u2' }), /FORBIDDEN/);
});
test('cancelOrder cancels own order', () => {
  assert.equal(cancelOrder({ ownerId: 'u1', status: 'PENDING_PAYMENT' }, { id: 'u1' }).status, 'CANCELLED');
});
