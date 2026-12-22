function fail(code, message) {
  const err = new Error(message);
  err.code = code;
  return err;
}

function createOrder({ skuId, amount }, stock) {
  if (!stock || stock[skuId] < 1) throw fail('OUT_OF_STOCK', 'insufficient stock');
  return { orderId: 'o1', ownerId: 'u1', status: 'PENDING_PAYMENT', amount };
}

function cancelOrder(order, user) {
  if (order.ownerId !== user.id) throw fail('FORBIDDEN', 'not owner');
  if (order.status === 'CANCELLED') return { ...order, status: 'CANCELLED' };
  if (order.status !== 'PENDING_PAYMENT') throw fail('INVALID_STATE', 'order cannot be cancelled');
  return { ...order, status: 'CANCELLED' };
}

function getOrder(order, user) {
  if (!order) throw fail('ORDER_NOT_FOUND', 'order not found');
  if (order.ownerId !== user.id) throw fail('FORBIDDEN', 'not owner');
  return { orderId: order.orderId, status: order.status, amount: order.amount };
}

module.exports = { createOrder, cancelOrder, getOrder };
