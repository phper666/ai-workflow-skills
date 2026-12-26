import json
import threading
import unittest
from http.client import HTTPConnection

from src.order_service.server import create_server
from src.order_service.store import Order, OrderStore


def _request(conn: HTTPConnection, method: str, path: str, headers: dict | None = None):
    conn.request(method, path, headers=headers or {})
    resp = conn.getresponse()
    body = resp.read()
    data = json.loads(body.decode("utf-8")) if body else None
    return resp.status, data


class OrderCancelApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = OrderStore()
        self.store.seed(
            Order(order_id="order-paid-001", owner_user_id="user-001", status="PAID"),
        )
        self.store.seed(
            Order(order_id="order-cancelled-001", owner_user_id="user-001", status="CANCELLED"),
        )
        self.store.seed(
            Order(order_id="order-shipped-001", owner_user_id="user-001", status="SHIPPED"),
        )
        # restock_count represents "already restocked once" for the cancelled seed
        self.store.set_restock_count("order-cancelled-001", 1)
        self.server = create_server(self.store, host="127.0.0.1", port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.conn = HTTPConnection("127.0.0.1", self.port, timeout=5)

    def tearDown(self) -> None:
        try:
            self.conn.close()
        finally:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=2)

    # TC-m1-001 / ACC-m1-01: PAID first cancel
    def test_cancel_paid_order_success_restocks_once(self) -> None:
        status, data = _request(
            self.conn, "POST", "/api/v1/orders/order-paid-001/cancel", {"X-User-Id": "user-001"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(data, {"orderId": "order-paid-001", "status": "CANCELLED", "restocked": True})
        self.assertEqual(self.store.get("order-paid-001").status, "CANCELLED")
        self.assertEqual(self.store.get_restock_count("order-paid-001"), 1)

    # TC-m1-002 / ACC-m1-02: CANCELLED repeat cancel idempotent
    def test_cancel_cancelled_order_idempotent_no_restock(self) -> None:
        status, data = _request(
            self.conn, "POST", "/api/v1/orders/order-cancelled-001/cancel", {"X-User-Id": "user-001"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(data, {"orderId": "order-cancelled-001", "status": "CANCELLED", "restocked": False})
        self.assertEqual(self.store.get("order-cancelled-001").status, "CANCELLED")
        self.assertEqual(self.store.get_restock_count("order-cancelled-001"), 1)

    # TC-m1-003 / ACC-m1-03: non-owner cancel forbidden
    def test_cancel_non_owner_returns_403_and_no_leak(self) -> None:
        status, data = _request(
            self.conn, "POST", "/api/v1/orders/order-paid-001/cancel", {"X-User-Id": "user-002"}
        )
        self.assertEqual(status, 403)
        self.assertEqual(data, {"code": "FORBIDDEN"})
        self.assertNotIn("orderId", data)
        self.assertNotIn("status", data)
        self.assertNotIn("restocked", data)
        self.assertEqual(self.store.get("order-paid-001").status, "PAID")
        self.assertEqual(self.store.get_restock_count("order-paid-001"), 0)

    # TC-m1-004 / ACC-m1-03: non-owner get forbidden
    def test_get_non_owner_returns_403_and_no_leak(self) -> None:
        status, data = _request(
            self.conn, "GET", "/api/v1/orders/order-paid-001", {"X-User-Id": "user-002"}
        )
        self.assertEqual(status, 403)
        self.assertEqual(data, {"code": "FORBIDDEN"})
        self.assertNotIn("orderId", data)
        self.assertNotIn("status", data)

    # TC-m1-005 / ACC-m1-04: SHIPPED cancel conflict
    def test_cancel_shipped_returns_409_and_no_change(self) -> None:
        status, data = _request(
            self.conn, "POST", "/api/v1/orders/order-shipped-001/cancel", {"X-User-Id": "user-001"}
        )
        self.assertEqual(status, 409)
        self.assertEqual(data, {"code": "ORDER_SHIPPED"})
        self.assertEqual(self.store.get("order-shipped-001").status, "SHIPPED")
        self.assertEqual(self.store.get_restock_count("order-shipped-001"), 0)

    # TC-m1-006 / ACC-m1-05: cancel missing order
    def test_cancel_missing_order_returns_404(self) -> None:
        status, data = _request(
            self.conn, "POST", "/api/v1/orders/order-missing/cancel", {"X-User-Id": "user-001"}
        )
        self.assertEqual(status, 404)
        self.assertEqual(data, {"code": "ORDER_NOT_FOUND"})

    # TC-m1-007 / ACC-m1-05: get missing order
    def test_get_missing_order_returns_404(self) -> None:
        status, data = _request(
            self.conn, "GET", "/api/v1/orders/order-missing", {"X-User-Id": "user-001"}
        )
        self.assertEqual(status, 404)
        self.assertEqual(data, {"code": "ORDER_NOT_FOUND"})

    # TC-m1-008/009/010 / ACC-m1-06: owner get returns status
    def test_get_paid_order_returns_status(self) -> None:
        status, data = _request(self.conn, "GET", "/api/v1/orders/order-paid-001", {"X-User-Id": "user-001"})
        self.assertEqual(status, 200)
        self.assertEqual(data, {"orderId": "order-paid-001", "status": "PAID"})

    def test_get_cancelled_order_returns_status(self) -> None:
        status, data = _request(self.conn, "GET", "/api/v1/orders/order-cancelled-001", {"X-User-Id": "user-001"})
        self.assertEqual(status, 200)
        self.assertEqual(data, {"orderId": "order-cancelled-001", "status": "CANCELLED"})

    def test_get_shipped_order_returns_status(self) -> None:
        status, data = _request(self.conn, "GET", "/api/v1/orders/order-shipped-001", {"X-User-Id": "user-001"})
        self.assertEqual(status, 200)
        self.assertEqual(data, {"orderId": "order-shipped-001", "status": "SHIPPED"})

    # TC-m1-011 / ACC-m1-07: missing X-User-Id on cancel
    def test_cancel_missing_user_header_returns_401_no_lookup(self) -> None:
        status, data = _request(self.conn, "POST", "/api/v1/orders/order-paid-001/cancel", {})
        self.assertEqual(status, 401)
        self.assertEqual(data, {"code": "UNAUTHORIZED"})
        self.assertNotIn("orderId", data)
        self.assertEqual(self.store.get("order-paid-001").status, "PAID")
        self.assertEqual(self.store.get_restock_count("order-paid-001"), 0)

    # TC-m1-012 / ACC-m1-07: missing X-User-Id on get
    def test_get_missing_user_header_returns_401_no_lookup(self) -> None:
        status, data = _request(self.conn, "GET", "/api/v1/orders/order-paid-001", {})
        self.assertEqual(status, 401)
        self.assertEqual(data, {"code": "UNAUTHORIZED"})
        self.assertNotIn("orderId", data)

    # TC-m1-013 / ACC-m1-07: empty X-User-Id on cancel
    def test_cancel_empty_user_header_returns_401(self) -> None:
        status, data = _request(
            self.conn, "POST", "/api/v1/orders/order-paid-001/cancel", {"X-User-Id": ""}
        )
        self.assertEqual(status, 401)
        self.assertEqual(data, {"code": "UNAUTHORIZED"})
        self.assertEqual(self.store.get("order-paid-001").status, "PAID")
        self.assertEqual(self.store.get_restock_count("order-paid-001"), 0)

    # TC-m1-014 / ACC-m1-07: whitespace X-User-Id on get
    def test_get_whitespace_user_header_returns_401(self) -> None:
        status, data = _request(
            self.conn, "GET", "/api/v1/orders/order-paid-001", {"X-User-Id": "   "}
        )
        self.assertEqual(status, 401)
        self.assertEqual(data, {"code": "UNAUTHORIZED"})
        self.assertNotIn("orderId", data)

    def test_cancel_then_get_reflects_cancelled(self) -> None:
        # extra: ensures state visible via GET after cancel
        status, data = _request(
            self.conn, "POST", "/api/v1/orders/order-paid-001/cancel", {"X-User-Id": "user-001"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "CANCELLED")
        conn2 = HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            status2, data2 = _request(conn2, "GET", "/api/v1/orders/order-paid-001", {"X-User-Id": "user-001"})
        finally:
            conn2.close()
        self.assertEqual(status2, 200)
        self.assertEqual(data2, {"orderId": "order-paid-001", "status": "CANCELLED"})


if __name__ == "__main__":
    unittest.main()
