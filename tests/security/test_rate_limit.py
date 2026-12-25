"""Security rate-limiter tests using only in-process synthetic requests."""
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.core.rate_limit import FixedWindowLimiter, SecurityRateLimitMiddleware


class TestRateLimit(unittest.TestCase):
    def test_limit_and_reset(self):
        now = [100.0]
        limiter = FixedWindowLimiter(2, 10, clock=lambda: now[0])
        self.assertEqual(limiter.retry_after("a"), 0)
        self.assertEqual(limiter.retry_after("a"), 0)
        self.assertEqual(limiter.retry_after("a"), 10)
        self.assertEqual(limiter.retry_after("b"), 0)
        now[0] += 10
        self.assertEqual(limiter.retry_after("a"), 0)

    def test_default_simulation_budget(self):
        limiter = FixedWindowLimiter(clock=lambda: 0.0)
        # Three devices at one reading/second plus 7 dashboard calls every 15s.
        for _ in range(180 + 28):
            self.assertEqual(limiter.retry_after("localhost"), 0)

    def test_bounded_clients(self):
        now = [100.0]
        limiter = FixedWindowLimiter(2, 10, 2, clock=lambda: now[0])
        self.assertEqual(limiter.retry_after("a"), 0)
        self.assertEqual(limiter.retry_after("b"), 0)
        self.assertEqual(limiter.retry_after("c"), 10)
        self.assertEqual(len(limiter.windows), 2)
        now[0] += 10
        self.assertEqual(limiter.retry_after("c"), 0)
        self.assertEqual(len(limiter.windows), 1)

    def test_http_429_and_untrusted_forwarding_header(self):
        app = FastAPI()
        app.add_middleware(SecurityRateLimitMiddleware, limit=2, window_seconds=60)

        @app.post("/api/v1/telemetry/")
        def telemetry():
            return {"status": "ok"}

        @app.get("/health")
        def health():
            return {"status": "ok"}

        @app.get("/events")
        def events():
            return []

        with TestClient(app) as client:
            for header in ("192.0.2.1", "192.0.2.2"):
                self.assertEqual(client.post("/api/v1/telemetry/", headers={
                    "X-Forwarded-For": header}).status_code, 200)
            blocked = client.post("/api/v1/telemetry/", headers={
                "X-Forwarded-For": "192.0.2.3"})
            self.assertEqual(blocked.status_code, 429)
            self.assertGreater(int(blocked.headers["Retry-After"]), 0)
            self.assertEqual(client.get("/events").status_code, 429)
            self.assertEqual(client.get("/health").status_code, 200)

    def test_production_app_wires_middleware(self):
        # Source check only: avoids importing the DB-dependent app in a unit test.
        import ast
        path = Path(__file__).resolve().parents[2] / "backend/app/main.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        wired = any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "add_middleware"
            and node.args
            and isinstance(node.args[0], ast.Name)
            and node.args[0].id == "SecurityRateLimitMiddleware"
            for node in ast.walk(tree)
        )
        self.assertTrue(wired)


if __name__ == "__main__":
    unittest.main()
