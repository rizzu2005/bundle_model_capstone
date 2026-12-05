import os
import unittest
from unittest.mock import patch

import psycopg2

import operations
from api import app


class DatabaseConnectionTest(unittest.TestCase):
    @patch("operations.psycopg2.connect")
    def test_neon_pool_defaults_to_tls_and_preserves_url_options(self, connect):
        url = "postgresql://demo@example-pooler.region.neon.tech/apm_dev?channel_binding=require"
        with patch.dict(os.environ, {"DATABASE_URL": url}):
            with operations.transaction():
                pass
        connect.assert_called_once_with(url, connect_timeout=12, sslmode="require")
        connect.return_value.close.assert_called_once()

    @patch("operations.psycopg2.connect")
    def test_direct_migration_uses_explicit_url_and_options(self, connect):
        direct = "postgresql://owner@example.region.neon.tech/apm_dev?sslmode=verify-full&connect_timeout=18"
        with patch.dict(os.environ, {"DATABASE_URL": "dbname=local", "DATABASE_MIGRATION_URL": direct}):
            with operations.transaction(write=True, migration=True):
                pass
        connect.assert_called_once_with(direct)

    @patch("operations.psycopg2.connect")
    def test_local_connection_keeps_local_defaults(self, connect):
        url = "postgresql://127.0.0.1:55432/postgres"
        with patch.dict(os.environ, {"DATABASE_URL": url}):
            with operations.transaction():
                pass
        connect.assert_called_once_with(url, connect_timeout=4)

    @patch("operations.psycopg2.connect")
    def test_neon_rejects_insecure_tls_without_connecting(self, connect):
        url = "postgresql://example.region.neon.tech/apm_dev?sslmode=disable"
        with patch.dict(os.environ, {"DATABASE_URL": url}):
            with self.assertRaises(psycopg2.OperationalError):
                with operations.transaction():
                    pass
        connect.assert_not_called()

    @patch("operations.psycopg2.connect", side_effect=psycopg2.OperationalError("opaque-test-secret"))
    def test_database_failure_keeps_sensitive_details_out_of_logs_and_response(self, _connect):
        with patch.dict(os.environ, {"DATABASE_URL": "dbname=local"}):
            with self.assertLogs("apm-api", "ERROR") as logs:
                result = app.test_client().get("/api/v1/dashboard")
        self.assertEqual(result.status_code, 503)
        self.assertNotIn("opaque-test-secret", result.get_data(as_text=True))
        self.assertNotIn("opaque-test-secret", "\n".join(logs.output))
