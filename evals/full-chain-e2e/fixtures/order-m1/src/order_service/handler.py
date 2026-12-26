from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from typing import Any

from .store import OrderStore


def _json_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _error(code: str) -> dict[str, str]:
    return {"code": code}


def _is_blank(value: str | None) -> bool:
    return value is None or value.strip() == ""


class OrderHandler(BaseHTTPRequestHandler):
    # set by server factory
    store: OrderStore

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        # keep tests/output quiet; real service would log structured events
        return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = _json_bytes(payload)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_user_id(self) -> str | None:
        # Header names are case-insensitive in BaseHTTPRequestHandler
        value = self.headers.get("X-User-Id")
        if _is_blank(value):
            return None
        return value.strip() if value is not None else None

    def _route(self) -> tuple[str, str] | None:
        # /api/v1/orders/{orderId} or /api/v1/orders/{orderId}/cancel
        path = self.path.split("?", 1)[0]
        prefix = "/api/v1/orders/"
        if not path.startswith(prefix):
            return None
        rest = path[len(prefix):]
        if not rest:
            return None
        parts = [p for p in rest.split("/") if p]
        if len(parts) == 1:
            return ("get", parts[0])
        if len(parts) == 2 and parts[1] == "cancel":
            return ("cancel", parts[0])
        return None

    def do_POST(self) -> None:  # noqa: N802
        route = self._route()
        if route is None or route[0] != "cancel":
            self._send_json(HTTPStatus.NOT_FOUND, _error("NOT_FOUND"))
            return
        _, order_id = route
        self._handle_cancel(order_id)

    def do_GET(self) -> None:  # noqa: N802
        route = self._route()
        if route is None or route[0] != "get":
            self._send_json(HTTPStatus.NOT_FOUND, _error("NOT_FOUND"))
            return
        _, order_id = route
        self._handle_get(order_id)

    def _handle_cancel(self, order_id: str) -> None:
        # Auth order: 401 (no lookup) -> 404 -> 403 -> state machine
        user_id = self._read_user_id()
        if user_id is None:
            self._send_json(HTTPStatus.UNAUTHORIZED, _error("UNAUTHORIZED"))
            return
        order = self.store.get(order_id)
        if order is None:
            self._send_json(HTTPStatus.NOT_FOUND, _error("ORDER_NOT_FOUND"))
            return
        if order.owner_user_id != user_id:
            self._send_json(HTTPStatus.FORBIDDEN, _error("FORBIDDEN"))
            return
        if order.status == "SHIPPED":
            self._send_json(HTTPStatus.CONFLICT, _error("ORDER_SHIPPED"))
            return
        try:
            status, restocked = self.store.cancel(order_id)
        except KeyError:
            self._send_json(HTTPStatus.NOT_FOUND, _error("ORDER_NOT_FOUND"))
            return
        except ValueError:
            self._send_json(HTTPStatus.CONFLICT, _error("ORDER_SHIPPED"))
            return
        self._send_json(HTTPStatus.OK, {"orderId": order_id, "status": status, "restocked": restocked})

    def _handle_get(self, order_id: str) -> None:
        # Auth order: 401 (no lookup) -> 404 -> 403 -> 200
        user_id = self._read_user_id()
        if user_id is None:
            self._send_json(HTTPStatus.UNAUTHORIZED, _error("UNAUTHORIZED"))
            return
        order = self.store.get(order_id)
        if order is None:
            self._send_json(HTTPStatus.NOT_FOUND, _error("ORDER_NOT_FOUND"))
            return
        if order.owner_user_id != user_id:
            self._send_json(HTTPStatus.FORBIDDEN, _error("FORBIDDEN"))
            return
        self._send_json(HTTPStatus.OK, {"orderId": order.order_id, "status": order.status})
