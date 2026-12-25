"""Test the actual events router without importing the database-dependent app."""
import ast
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.events import EVENTS, router

STUDENT = "synthetic-student-" + "s" * 32
ADMIN = "synthetic-admin-" + "a" * 32
SERVICE = "synthetic-service-" + "b" * 32
SAMPLE = {"device_id": "sensor-001", "timestamp": "2026-11-09T10:00:00Z",
          "sensor_type": "temperature", "value": 24.5, "unit": "C"}


class TestRoleBasedAccess(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "STUDENT_API_TOKEN": STUDENT, "ADMIN_API_TOKEN": ADMIN,
            "BACKEND_API_TOKEN": SERVICE,
        }, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        EVENTS.clear()
        self.addCleanup(EVENTS.clear)
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    @staticmethod
    def auth(token):
        return {"Authorization": "Bearer " + token}

    def test_admin_can_create_event(self):
        response = self.client.post("/events", json=SAMPLE, headers=self.auth(ADMIN))
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(EVENTS), 1)
        self.assertIn("event_id", response.json())

    def test_student_cannot_create_event(self):
        response = self.client.post("/events", json=SAMPLE, headers=self.auth(STUDENT))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(EVENTS, [])

    def test_student_and_admin_can_read(self):
        self.assertEqual(self.client.post("/events", json=SAMPLE, headers=self.auth(ADMIN)).status_code, 201)
        for token in (STUDENT, ADMIN):
            response = self.client.get("/events", headers=self.auth(token))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.json()), 1)

    def test_no_token_denied(self):
        self.assertEqual(self.client.get("/events").status_code, 401)
        self.assertEqual(self.client.post("/events", json=SAMPLE).status_code, 401)
        self.assertEqual(EVENTS, [])

    def test_invalid_token_denied(self):
        self.assertEqual(self.client.post("/events", json=SAMPLE,
                         headers=self.auth("not-a-role-token")).status_code, 401)

    def test_backend_token_not_an_admin_token(self):
        self.assertEqual(self.client.post("/events", json=SAMPLE, headers={
            "Authorization": "Bearer " + SERVICE, "X-Backend-Token": SERVICE
        }).status_code, 401)

    def test_role_header_cannot_elevate_student(self):
        response = self.client.post("/events", json=SAMPLE,
                                    headers={**self.auth(STUDENT), "X-Role": "admin"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(EVENTS, [])

    def test_role_token_reuse_fails_closed(self):
        os.environ["ADMIN_API_TOKEN"] = STUDENT
        self.assertEqual(self.client.post("/events", json=SAMPLE,
                         headers=self.auth(STUDENT)).status_code, 503)
        self.assertEqual(EVENTS, [])

    def test_service_token_reuse_fails_closed(self):
        os.environ["ADMIN_API_TOKEN"] = SERVICE
        self.assertEqual(self.client.post("/events", json=SAMPLE,
                         headers=self.auth(SERVICE)).status_code, 503)

    def test_unconfigured_or_placeholder_fails_closed(self):
        for value in ("", "replace-with-independent-admin-token"):
            os.environ["ADMIN_API_TOKEN"] = value
            self.assertEqual(self.client.get("/events", headers=self.auth(STUDENT)).status_code, 503)

    def test_role_logs_do_not_expose_credentials(self):
        with self.assertLogs("backend.app.core.rbac", level="WARNING") as logs:
            self.client.post("/events", json=SAMPLE, headers=self.auth(STUDENT))
        self.assertNotIn(STUDENT, " ".join(logs.output))
        self.assertNotIn(ADMIN, " ".join(logs.output))

    def test_main_wires_actual_router(self):
        tree = ast.parse((Path(__file__).resolve().parents[2] /
                         "backend/app/main.py").read_text(encoding="utf-8"))
        self.assertTrue(any(isinstance(n, ast.Call) and
                            isinstance(n.func, ast.Attribute) and
                            n.func.attr == "include_router" and n.args and
                            isinstance(n.args[0], ast.Name) and n.args[0].id == "events_router"
                            for n in ast.walk(tree)))
