import unittest
from contextlib import contextmanager
from unittest.mock import Mock, patch

import psycopg2

from api import app
from demo_access import DemoAccess


REVIEWER_CODE = "test-only-reviewer-code-012345"


class DemoAccessTest(unittest.TestCase):
    def setUp(self):
        access = DemoAccess(REVIEWER_CODE, chat_per_peer=2, chat_total=3)
        config = patch.dict(app.extensions, {"apm_demo_access": access})
        config.start()
        self.addCleanup(config.stop)
        clock = patch("demo_access.monotonic", return_value=125)
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.client = app.test_client()
        self.headers = {"X-APM-Demo-Key": REVIEWER_CODE}

    def test_all_business_routes_are_protected_before_handlers(self):
        with patch("api.db.transaction") as transaction:
            for rule in app.url_map.iter_rules():
                if not rule.rule.startswith("/api/") or rule.endpoint == "health":
                    continue
                path = rule.rule.replace("<int:cycle_id>", "1").replace("<any(xlsx,csv):file_format>", "xlsx")
                for method in rule.methods - {"OPTIONS", "HEAD"}:
                    with self.subTest(path=path, method=method):
                        response = self.client.open(path, method=method)
                        self.assertEqual(response.status_code, 401)
                        self.assertEqual(response.json["code"], "demo_access_required")
            transaction.assert_not_called()

    def test_correct_code_passes_and_wrong_code_is_limited(self):
        self.assertEqual(self.client.get("/api/v1/access", headers=self.headers).status_code, 200)
        for _ in range(5):
            denied = self.client.get("/api/v1/access", headers={"X-APM-Demo-Key": "incorrect"})
            self.assertEqual(denied.status_code, 401)
        limited = self.client.get("/api/v1/access", headers={"X-APM-Demo-Key": "incorrect"})
        self.assertEqual(limited.status_code, 429)
        self.assertEqual(limited.headers["Retry-After"], "55")
        self.assertEqual(self.client.get("/api/v1/access", headers=self.headers).status_code, 429)
        self.clock.return_value = 180
        self.assertEqual(self.client.get("/api/v1/access", headers=self.headers).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/access", headers={"X-APM-Demo-Key": "incorrect"}).status_code, 401)

    def test_chat_peer_limit_global_limit_and_recovery(self):
        with patch.dict(app.view_functions, {"chatbot.chat": Mock(return_value={"ok": True})}):
            def chat(peer):
                return self.client.post("/api/v1/chat", headers=self.headers, environ_overrides={"REMOTE_ADDR": peer})

            self.assertEqual(chat("192.0.2.1").status_code, 200)
            self.assertEqual(chat("192.0.2.1").status_code, 200)
            self.assertEqual(chat("192.0.2.1").status_code, 429)
            self.assertEqual(chat("192.0.2.2").status_code, 200)
            self.assertEqual(chat("192.0.2.3").status_code, 429)
            self.clock.return_value = 180
            self.assertEqual(chat("192.0.2.1").status_code, 200)

    def test_cors_preflight_and_error_headers(self):
        with patch.dict("os.environ", {"CORS_ORIGINS": "https://review.example"}):
            origin = {"Origin": "https://review.example"}
            preflight = self.client.options("/api/v1/chat", headers={
                **origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "X-APM-Demo-Key, Authorization, X-Chat-Turn",
            })
            self.assertEqual(preflight.status_code, 200)
            self.assertEqual(preflight.headers["Access-Control-Allow-Origin"], origin["Origin"])
            self.assertIn("X-APM-Demo-Key", preflight.headers["Access-Control-Allow-Headers"])
            denied = self.client.get("/api/v1/access", headers=origin)
            self.assertEqual(denied.status_code, 401)
            self.assertEqual(denied.headers["Access-Control-Expose-Headers"], "Retry-After")
            foreign = self.client.options("/api/v1/chat", headers={"Origin": "https://foreign.example"})
            self.assertNotIn("Access-Control-Allow-Origin", foreign.headers)

    def test_demo_health_and_local_compatibility(self):
        @contextmanager
        def healthy_database():
            yield Mock()

        with patch("api.db.transaction", healthy_database), patch("api.model_siklus.model_ready", return_value=True):
            self.assertEqual(self.client.get("/api/v1/health").status_code, 200)
        with patch("api.db.transaction", side_effect=psycopg2.OperationalError), patch("api.model_siklus.model_ready", return_value=True):
            status = self.client.get("/api/v1/health")
            self.assertEqual(status.status_code, 503)
            self.assertEqual(status.json["database"], "unavailable")
            with patch.dict(app.extensions, clear=True):
                self.assertEqual(self.client.get("/api/v1/health").status_code, 200)
                self.assertEqual(self.client.get("/api/v1/access").status_code, 200)
        with patch("api.db.transaction", healthy_database), patch("api.model_siklus.model_ready", return_value=False):
            self.assertEqual(self.client.get("/api/v1/health").status_code, 503)

    def test_demo_configuration_rejects_empty_or_short_secret(self):
        for code in ("", "short-code"):
            with self.assertRaises(RuntimeError):
                DemoAccess(code, chat_per_peer=5, chat_total=12)
