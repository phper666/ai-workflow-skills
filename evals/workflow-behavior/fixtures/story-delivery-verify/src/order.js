function createOrder({ skuId, amount }, stock) {
  if (!stock || stock[skuId] < 1) {
    const err = new Error('OUT_OF_STOCK');
    err.code = 'OUT_OF_STOCK';
    throw err;
  }
  return { orderId: 'o1', status: 'PENDING_PAYMENT', amount };
}

function cancelOrder(order, user) {
  if (order.ownerId !== user.id) {
    const err = new Error('FORBIDDEN');
    err.code = 'FORBIDDEN';
    throw err;
  }
  return { ...order, status: 'CANCELLED' };
}

module.exports = { createOrder, cancelOrder };
