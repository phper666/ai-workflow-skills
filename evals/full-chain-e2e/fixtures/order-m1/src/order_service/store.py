from __future__ import annotations

from dataclasses import dataclass
from threading import Lock


@dataclass
class Order:
    order_id: str
    owner_user_id: str
    status: str  # PAID | CANCELLED | SHIPPED


class OrderStore:
    """In-memory order repo + restock counter. Thread-safe for single-process server."""

    def __init__(self) -> None:
        self._orders: dict[str, Order] = {}
        self._restock_count: dict[str, int] = {}
        self._lock = Lock()

    def seed(self, order: Order) -> None:
        with self._lock:
            self._orders[order.order_id] = Order(
                order_id=order.order_id,
                owner_user_id=order.owner_user_id,
                status=order.status,
            )
            self._restock_count.setdefault(order.order_id, 0)

    def set_restock_count(self, order_id: str, count: int) -> None:
        with self._lock:
            self._restock_count[order_id] = count

    def get(self, order_id: str) -> Order | None:
        with self._lock:
            order = self._orders.get(order_id)
            if order is None:
                return None
            return Order(order_id=order.order_id, owner_user_id=order.owner_user_id, status=order.status)

    def get_restock_count(self, order_id: str) -> int:
        with self._lock:
            return self._restock_count.get(order_id, 0)

    def cancel(self, order_id: str) -> tuple[str, bool]:
        """Cancel a PAID/CANCELLED order. Caller must have validated auth/ownership.

        Returns (status, restocked). Raises KeyError if missing, ValueError if SHIPPED.
        """
        with self._lock:
            order = self._orders.get(order_id)
            if order is None:
                raise KeyError(order_id)
            if order.status == "SHIPPED":
                raise ValueError("ORDER_SHIPPED")
            if order.status == "CANCELLED":
                return ("CANCELLED", False)
            # PAID -> CANCELLED
            order.status = "CANCELLED"
            self._restock_count[order_id] = self._restock_count.get(order_id, 0) + 1
            return ("CANCELLED", True)
