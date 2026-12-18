export function createOrder(input) {
  if (!input.skuId) throw new Error("skuId required");
  return { orderId: "ORD-1", status: "PENDING_PAYMENT" };
}
