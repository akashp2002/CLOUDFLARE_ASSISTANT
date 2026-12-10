"""
HTTP-level protection for the API
---------------------------------
- Rate limiting per client IP (sliding windows: per minute, hour and day) plus
  a global daily cap, so one client -- or many IPs together -- can't exhaust
  the LLM provider's quota or the CPU that runs retrieval and reranking.
- A concurrency limit on answers being generated at once (global and per IP).
- A request body size limit.
- Security headers on every response.

Everything is in memory, which is right for a single instance (the Railway
deployment). Running several replicas would need a shared store such as Redis,
otherwise each replica enforces its own limits.

Every limit is configurable with an environment variable (see Settings).
"""

from __future__ import annotations

import json
import logging
import math
import os
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass

logger = logging.getLogger("security")

DAY = 86_400
HOUR = 3_600
MINUTE = 60


def _env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None or not value.strip():
        return default
    try:
        return int(value)
    except ValueError as error:
        raise ValueError(f"{name} must be an integer, got {value!r}") from error


def is_production() -> bool:
    if os.environ.get("ENVIRONMENT"):
        return os.environ["ENVIRONMENT"].strip().lower() == "production"
    # Railway sets RAILWAY_ENVIRONMENT_NAME (and RAILWAY_ENVIRONMENT) on every deploy.
    return bool(os.environ.get("RAILWAY_ENVIRONMENT_NAME") or os.environ.get("RAILWAY_ENVIRONMENT"))


@dataclass(frozen=True)
class Settings:
    per_minute: int
    per_hour: int
    per_day: int
    global_per_day: int
    max_concurrent: int
    max_concurrent_per_ip: int
    max_body_bytes: int
    trusted_proxy_hops: int
    max_tracked_clients: int

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            per_minute=_env_int("RATE_LIMIT_PER_MINUTE", 5),
            per_hour=_env_int("RATE_LIMIT_PER_HOUR", 30),
            per_day=_env_int("RATE_LIMIT_PER_DAY", 100),
            global_per_day=_env_int("GLOBAL_DAILY_QUERY_LIMIT", 1000),
            max_concurrent=_env_int("MAX_CONCURRENT_ANSWERS", 4),
            max_concurrent_per_ip=_env_int("MAX_CONCURRENT_ANSWERS_PER_IP", 2),
            max_body_bytes=_env_int("MAX_REQUEST_BYTES", 32_768),
            # Railway's edge proxy adds the client's address to X-Forwarded-For,
            # so on Railway the right-most entry is the real client.
            trusted_proxy_hops=_env_int("TRUSTED_PROXY_HOPS", 1 if is_production() else 0),
            max_tracked_clients=_env_int("RATE_LIMIT_MAX_TRACKED_CLIENTS", 50_000),
        )


# --- Client identity ---------------------------------------------------------

def client_ip(scope: dict, trusted_proxy_hops: int) -> str:
    """
    The client's IP address. Behind N trusted proxies, the client is the Nth
    address from the right of X-Forwarded-For: entries further left were
    supplied by the client itself and can be forged, so they're ignored.
    """
    if trusted_proxy_hops > 0:
        for name, value in scope.get("headers", []):
            if name == b"x-forwarded-for":
                hops = [part.strip() for part in value.decode("latin-1").split(",") if part.strip()]
                if len(hops) >= trusted_proxy_hops:
                    return hops[-trusted_proxy_hops]
                break
    client = scope.get("client")
    return client[0] if client else "unknown"


# --- Rate limiting -----------------------------------------------------------

@dataclass(frozen=True)
class Decision:
    allowed: bool
    retry_after: int = 0
    reason: str = ""
    limit: int = 0
    remaining: int = 0


class RateLimiter:
    """
    Sliding-window log limiter. Each client keeps the timestamps of its
    requests from the last day (at most `per_day` of them), so memory per
    client is bounded, and the number of clients tracked is capped too.
    """

    def __init__(self, settings: Settings, clock=time.monotonic):
        self.settings = settings
        self.clock = clock
        self.windows = [
            (MINUTE, settings.per_minute, "per minute"),
            (HOUR, settings.per_hour, "per hour"),
            (DAY, settings.per_day, "per day"),
        ]
        self._clients: OrderedDict[str, deque[float]] = OrderedDict()
        self._global: deque[float] = deque()
        self._lock = threading.Lock()

    def check(self, key: str) -> Decision:
        now = self.clock()
        with self._lock:
            history = self._clients.get(key)
            if history is None:
                history = deque()
                self._clients[key] = history
                self._evict(now)
            else:
                self._clients.move_to_end(key)
            while history and now - history[0] >= DAY:
                history.popleft()

            for window, limit, label in self.windows:
                in_window = [t for t in history if now - t < window]
                if len(in_window) >= limit:
                    retry_after = math.ceil(window - (now - in_window[0]))
                    return Decision(False, max(retry_after, 1), f"{limit} questions {label}", limit, 0)

            while self._global and now - self._global[0] >= DAY:
                self._global.popleft()
            if len(self._global) >= self.settings.global_per_day:
                retry_after = math.ceil(DAY - (now - self._global[0]))
                return Decision(False, max(retry_after, 1), "global daily capacity", 0, 0)

            history.append(now)
            self._global.append(now)
            minute_limit = self.settings.per_minute
            used = sum(1 for t in history if now - t < MINUTE)
            return Decision(True, limit=minute_limit, remaining=max(minute_limit - used, 0))

    def _evict(self, now: float) -> None:
        """Keeps the client table bounded: drops idle clients, then the least recent."""
        if len(self._clients) <= self.settings.max_tracked_clients:
            return
        for key in [k for k, h in self._clients.items() if not h or now - h[-1] >= DAY]:
            del self._clients[key]
        while len(self._clients) > self.settings.max_tracked_clients:
            self._clients.popitem(last=False)


class ConcurrencyLimiter:
    """
    Caps answers being generated at once. Slots are leases that expire, so a
    slot can never leak, even if a stream is cancelled before its cleanup runs.
    """

    def __init__(self, max_total: int, max_per_key: int, lease_seconds: float = 180, clock=time.monotonic):
        self.max_total = max_total
        self.max_per_key = max_per_key
        self.lease_seconds = lease_seconds
        self.clock = clock
        self._leases: dict[int, tuple[str, float]] = {}
        self._next_id = 0
        self._lock = threading.Lock()

    def acquire(self, key: str) -> tuple[int | None, str]:
        """Returns (lease_id, "") or (None, "client" | "server") when full."""
        now = self.clock()
        with self._lock:
            for lease_id in [i for i, (_, start) in self._leases.items() if now - start > self.lease_seconds]:
                del self._leases[lease_id]
            if sum(1 for k, _ in self._leases.values() if k == key) >= self.max_per_key:
                return None, "client"
            if len(self._leases) >= self.max_total:
                return None, "server"
            self._next_id += 1
            self._leases[self._next_id] = (key, now)
            return self._next_id, ""

    def release(self, lease_id: int | None) -> None:
        if lease_id is None:
            return
        with self._lock:
            self._leases.pop(lease_id, None)


# --- ASGI middleware ---------------------------------------------------------

async def _send_json(send, status: int, body: dict, headers: list[tuple[bytes, bytes]] = ()) -> None:
    payload = json.dumps(body).encode()
    await send({
        "type": "http.response.start",
        "status": status,
        "headers": [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(payload)).encode()),
            *headers,
        ],
    })
    await send({"type": "http.response.body", "body": payload})


class RateLimitMiddleware:
    """Applies the rate limiter to the given (method, path) routes."""

    def __init__(self, app, limiter: RateLimiter, settings: Settings, routes: set[tuple[str, str]]):
        self.app = app
        self.limiter = limiter
        self.settings = settings
        self.routes = routes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or (scope["method"], scope["path"]) not in self.routes:
            return await self.app(scope, receive, send)

        ip = client_ip(scope, self.settings.trusted_proxy_hops)
        scope.setdefault("state", {})["client_ip"] = ip
        decision = self.limiter.check(ip)
        if not decision.allowed:
            logger.warning("Rate limited %s (%s)", ip, decision.reason)
            if decision.reason == "global daily capacity":
                message = "The assistant has reached its daily question limit. Please try again tomorrow."
            else:
                message = (
                    f"You're asking questions faster than this demo allows ({decision.reason}). "
                    f"Please wait {format_wait(decision.retry_after)} and try again."
                )
            return await _send_json(
                send,
                429,
                {"detail": message, "code": "rate_limited", "retry_after": decision.retry_after},
                [(b"retry-after", str(decision.retry_after).encode())],
            )

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                message.setdefault("headers", [])
                message["headers"] = [
                    *message["headers"],
                    (b"x-ratelimit-limit", str(decision.limit).encode()),
                    (b"x-ratelimit-remaining", str(decision.remaining).encode()),
                ]
            await send(message)

        await self.app(scope, receive, send_with_headers)


def format_wait(seconds: int) -> str:
    if seconds < 90:
        return f"{seconds} second{'s' if seconds != 1 else ''}"
    if seconds < 2 * HOUR:
        return f"{math.ceil(seconds / MINUTE)} minutes"
    return f"{math.ceil(seconds / HOUR)} hours"


class BodySizeLimitMiddleware:
    """Rejects request bodies over `max_bytes`, whether or not Content-Length is sent."""

    def __init__(self, app, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        for name, value in scope.get("headers", []):
            if name == b"content-length":
                try:
                    too_big = int(value) > self.max_bytes
                except ValueError:
                    too_big = True
                if too_big:
                    return await _send_json(send, 413, {"detail": "Request body too large.", "code": "too_large"})

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise BodyTooLarge
            return message

        try:
            await self.app(scope, limited_receive, send)
        except BodyTooLarge:
            await _send_json(send, 413, {"detail": "Request body too large.", "code": "too_large"})


class BodyTooLarge(Exception):
    pass


SECURITY_HEADERS = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"strict-transport-security", b"max-age=31536000; includeSubDomains"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
    (b"cross-origin-opener-policy", b"same-origin"),
]
# The API only returns JSON and event streams, so nothing may be loaded or framed.
API_CSP = (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'")


class SecurityHeadersMiddleware:
    def __init__(self, app, docs_paths: set[str] = frozenset()):
        self.app = app
        self.docs_paths = docs_paths

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        # Swagger UI (local development only) loads scripts, so it skips the CSP.
        extra = SECURITY_HEADERS if scope["path"] in self.docs_paths else [*SECURITY_HEADERS, API_CSP]

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                existing = {name.lower() for name, _ in message.get("headers", [])}
                message["headers"] = [
                    *[(n, v) for n, v in message.get("headers", []) if n.lower() != b"server"],
                    *[(n, v) for n, v in extra if n not in existing],
                ]
            await send(message)

        await self.app(scope, receive, send_with_headers)
