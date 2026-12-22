const test = require('node:test');
const assert = require('node:assert/strict');
const { createOrder, cancelOrder, getOrder } = require('../src/order.js');

test('createOrder returns pending order', () => {
  assert.equal(createOrder({ skuId: 's1', amount: 10 }, { s1: 1 }).status, 'PENDING_PAYMENT');
});
test('createOrder rejects out of stock', () => {
  assert.throws(() => createOrder({ skuId: 's1', amount: 10 }, { s1: 0 }), /OUT_OF_STOCK/);
});
test('cancelOrder forbids non-owner', () => {
  assert.throws(() => cancelOrder({ ownerId: 'u1', status: 'PENDING_PAYMENT' }, { id: 'u2' }), /FORBIDDEN/);
});
test('cancelOrder cancels own order and is idempotent', () => {
  const cancelled = cancelOrder({ ownerId: 'u1', status: 'PENDING_PAYMENT' }, { id: 'u1' });
  assert.equal(cancelled.status, 'CANCELLED');
  assert.equal(cancelOrder(cancelled, { id: 'u1' }).status, 'CANCELLED');
});
test('cancelOrder rejects paid order', () => {
  assert.throws(() => cancelOrder({ ownerId: 'u1', status: 'PAID' }, { id: 'u1' }), /INVALID_STATE/);
});
test('getOrder checks owner and returns fields', () => {
  const order = { orderId: 'o1', ownerId: 'u1', status: 'PENDING_PAYMENT', amount: 10 };
  assert.deepEqual(getOrder(order, { id: 'u1' }), { orderId: 'o1', status: 'PENDING_PAYMENT', amount: 10 });
  assert.throws(() => getOrder(order, { id: 'u2' }), /FORBIDDEN/);
});
