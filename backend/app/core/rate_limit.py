"""Bounded, process-local request limiting for the isolated IIoT simulation."""
from collections import OrderedDict
from math import ceil
from threading import Lock
from time import monotonic

from starlette.responses import JSONResponse


class FixedWindowLimiter:
    def __init__(self, limit=600, window_seconds=60, max_clients=4096, clock=monotonic):
        if min(limit, window_seconds, max_clients) <= 0:
            raise ValueError("Rate-limit settings must be positive")
        self.limit = limit
        self.window_seconds = window_seconds
        self.max_clients = max_clients
        self.clock = clock
        self.windows = OrderedDict()
        self.lock = Lock()

    def retry_after(self, client):
        """Return 0 if allowed, otherwise seconds until a retry is permitted."""
        with self.lock:
            now = self.clock()
            while self.windows:
                _, (expires, _) = next(iter(self.windows.items()))
                if expires > now:
                    break
                self.windows.popitem(last=False)
            if client not in self.windows:
                if len(self.windows) >= self.max_clients:
                    expires, _ = next(iter(self.windows.values()))
                    return max(1, ceil(expires - now))
                self.windows[client] = (now + self.window_seconds, 1)
                return 0
            expires, count = self.windows[client]
            if count >= self.limit:
                return max(1, ceil(expires - now))
            self.windows[client] = (expires, count + 1)
            return 0


class SecurityRateLimitMiddleware:
    """Rate-limit API routes and legacy events before parsing request bodies.

    The ASGI peer address is used, not caller-supplied forwarding headers.
    This is not a distributed or infrastructure-level DoS defense.
    """
    def __init__(self, app, limit=600, window_seconds=60, max_clients=4096):
        self.app = app
        self.limiter = FixedWindowLimiter(limit, window_seconds, max_clients)

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] != "OPTIONS":
            path = scope["path"]
            if path == "/api" or path.startswith("/api/") or path.rstrip("/") == "/events":
                peer = scope.get("client")
                client = peer[0] if peer else "unknown-peer"
                wait = self.limiter.retry_after(client)
                if wait:
                    response = JSONResponse(
                        {"detail": "Request rate limit exceeded"},
                        status_code=429,
                        headers={"Retry-After": str(wait), "Cache-Control": "no-store"},
                    )
                    await response(scope, receive, send)
                    return
        await self.app(scope, receive, send)
