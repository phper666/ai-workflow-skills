from __future__ import annotations

import argparse
from http.server import ThreadingHTTPServer

from .handler import OrderHandler
from .store import Order, OrderStore


def create_server(store: OrderStore, host: str = "127.0.0.1", port: int = 8080) -> ThreadingHTTPServer:
    """Create an HTTP server bound to host:port. Use port=0 for ephemeral port."""

    handler = type("BoundOrderHandler", (OrderHandler,), {"store": store})
    return ThreadingHTTPServer((host, port), handler)


def build_demo_store() -> OrderStore:
    store = OrderStore()
    store.seed(Order(order_id="order-paid-001", owner_user_id="user-001", status="PAID"))
    store.seed(Order(order_id="order-cancelled-001", owner_user_id="user-001", status="CANCELLED"))
    store.seed(Order(order_id="order-shipped-001", owner_user_id="user-001", status="SHIPPED"))
    store.set_restock_count("order-cancelled-001", 1)
    return store


def main() -> None:
    parser = argparse.ArgumentParser(description="Order cancel service (in-memory)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    server = create_server(build_demo_store(), host=args.host, port=args.port)
    print(f"order-cancel-service listening on http://{args.host}:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
