function applyDiscount(amount, discount) {
  if (discount.type === "FIXED") {
    return Math.max(0, amount - discount.value);
  }
  if (discount.type === "PERCENT") {
    return Math.max(0, amount - discount.value);
  }
  return amount;
}

module.exports = { applyDiscount };
