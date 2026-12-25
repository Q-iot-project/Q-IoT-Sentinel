"""TC-07: test real PostgreSQL access using a disposable, migrated local database.

Explicit opt-in only. This creates fixture roles and synthetic data; dispose of
the whole test instance afterward. Does not touch the team's shared database.
"""
import os
import secrets
import unittest
from pathlib import Path
from uuid import uuid4


@unittest.skipUnless(os.getenv("QIOT_ALLOW_DISPOSABLE_DB_TEST") == "1",
                     "Requires an explicitly enabled disposable PostgreSQL instance")
class TestPostgresSecurity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        if os.getenv("DB_NAME") != "qiot_security_test" or os.getenv("DB_HOST") != "127.0.0.1":
            raise RuntimeError("Only loopback database qiot_security_test is allowed")

        cls.psycopg = psycopg
        cls.connection = {
            "host": "127.0.0.1", "port": int(os.getenv("DB_PORT", "5432")),
            "dbname": "qiot_security_test", "connect_timeout": 5,
        }
        cls.service_password = secrets.token_urlsafe(32)
        cls.restricted_password = secrets.token_urlsafe(32)
        cls.device = "security-test-" + uuid4().hex
        with psycopg.connect(**cls.connection, user=os.environ["DB_USER"],
                             password=os.environ["DB_PASSWORD"], autocommit=True) as admin:
            with admin.cursor() as cur:
                cur.execute("SELECT current_database()")
                if cur.fetchone()[0] != "qiot_security_test":
                    raise RuntimeError("Unexpected database")
                # A disposable fresh instance is required; do not reuse
                # existing roles or overwrite their credentials.
                cur.execute("CREATE ROLE qiot_telemetry_service NOLOGIN")
                for name, password in (
                    ("qiot_test_service", cls.service_password),
                    ("qiot_test_restricted", cls.restricted_password),
                ):
                    cur.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                        sql.Identifier(name), sql.Literal(password)))
                cur.execute("GRANT qiot_telemetry_service TO qiot_test_service")
                policy = Path(__file__).resolve().parents[2] / "backend/security/telemetry_privileges.sql"
                cur.execute(policy.read_text(encoding="utf-8"), prepare=False)
                cur.execute(
                    "INSERT INTO public.devices "
                    "(device_id,sensor_id,sensor_type,unit) VALUES (%s,%s,%s,%s)",
                    (cls.device, "synthetic", "temperature", "C")
                )

    def connect_service(self):
        return self.psycopg.connect(**self.connection, user="qiot_test_service",
                                    password=self.service_password)

    def connect_restricted(self):
        return self.psycopg.connect(**self.connection, user="qiot_test_restricted",
                                    password=self.restricted_password)

    def assert_denied(self, connect, sql, params=None):
        with connect() as connection:
            with self.assertRaises(self.psycopg.errors.InsufficientPrivilege) as caught:
                connection.execute(sql, params)
            self.assertEqual(caught.exception.sqlstate, "42501")
            connection.rollback()

    def test_service_can_read_insert_and_update_last_seen(self):
        with self.connect_service() as connection:
            self.assertEqual(connection.execute(
                "SELECT device_id FROM public.devices WHERE device_id=%s", (self.device,)
            ).fetchone()[0], self.device)
            row_id = connection.execute(
                "INSERT INTO public.telemetry "
                "(device_id,sensor_id,sensor_type,value,unit,timestamp) "
                "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
                (self.device, "synthetic", "temperature", 25.0, "C", 1800000000)
            ).fetchone()[0]
            self.assertEqual(connection.execute(
                "SELECT value FROM public.telemetry WHERE id=%s", (row_id,)
            ).fetchone()[0], 25.0)
            self.assertEqual(connection.execute(
                "UPDATE public.devices SET last_seen=now() WHERE device_id=%s", (self.device,)
            ).rowcount, 1)
            connection.rollback()

    def test_restricted_account_cannot_read_devices(self):
        self.assert_denied(self.connect_restricted, "SELECT * FROM public.devices")

    def test_restricted_account_cannot_read_telemetry(self):
        self.assert_denied(self.connect_restricted, "SELECT * FROM public.telemetry")

    def test_restricted_account_cannot_insert_telemetry(self):
        self.assert_denied(self.connect_restricted,
            "INSERT INTO public.telemetry "
            "(device_id,sensor_id,sensor_type,value,unit,timestamp) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            (self.device, "synthetic", "temperature", 25.0, "C", 1800000000))

    def test_service_cannot_delete_telemetry(self):
        self.assert_denied(self.connect_service,
                           "DELETE FROM public.telemetry WHERE device_id=%s", (self.device,))

    def test_service_cannot_modify_telemetry(self):
        self.assert_denied(self.connect_service,
                           "UPDATE public.telemetry SET value=99 WHERE device_id=%s", (self.device,))

    def test_service_cannot_change_device_identity(self):
        self.assert_denied(self.connect_service,
                           "UPDATE public.devices SET sensor_id='changed' WHERE device_id=%s",
                           (self.device,))

    def test_service_cannot_create_schema_objects(self):
        self.assert_denied(self.connect_service,
                           "CREATE TABLE public.security_test_unexpected(id int)")
