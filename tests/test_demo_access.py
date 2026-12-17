import unittest
from contextlib import contextmanager
from unittest.mock import Mock, patch

import psycopg2

from api import app
from demo_access import DemoAccess, SESSION_COOKIE, SESSION_SECONDS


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
                if not rule.rule.startswith("/api/") or rule.endpoint in {"health", "end_reviewer_session"}:
                    continue
                path = rule.rule.replace("<int:cycle_id>", "1").replace("<any(xlsx,csv):file_format>", "xlsx")
                for method in rule.methods - {"OPTIONS", "HEAD"}:
                    with self.subTest(path=path, method=method):
                        response = self.client.open(path, method=method)
                        self.assertEqual(response.status_code, 401)
                        self.assertEqual(response.json["code"], "demo_access_required")
            transaction.assert_not_called()

    def test_cookie_session_attributes_expiry_and_isolation(self):
        base = "https://localhost"
        response = self.client.post("/api/v1/access", headers=self.headers, base_url=base)
        self.assertEqual(response.json, {"ok": True, "expiresIn": SESSION_SECONDS})
        cookie = response.headers["Set-Cookie"]
        for attribute in ("HttpOnly", "Secure", "SameSite=Lax", "Path=/api/v1", f"Max-Age={SESSION_SECONDS}"):
            self.assertIn(attribute, cookie)
        self.assertNotIn(REVIEWER_CODE, cookie)
        self.assertNotIn("Domain=", cookie)
        self.assertEqual(self.client.get("/api/v1/access", base_url=base).status_code, 200)
        self.assertEqual(app.test_client().get("/api/v1/access", base_url=base).status_code, 401)
        with patch("itsdangerous.TimestampSigner.get_timestamp", return_value=0):
            expired = app.extensions["apm_demo_access"].issue_session()
        self.client.set_cookie(SESSION_COOKIE, expired, path="/api/v1")
        self.assertEqual(self.client.get("/api/v1/access", base_url=base).status_code, 401)
        self.client.set_cookie(SESSION_COOKIE, expired + "invalid", path="/api/v1")
        self.assertEqual(self.client.get("/api/v1/access", base_url=base).status_code, 401)

    def test_cookie_mutations_require_header_and_logout_clears_cookie(self):
        self.client.post("/api/v1/access", headers=self.headers)
        with patch.dict(app.view_functions, {"chatbot.chat": Mock(return_value={"ok": True})}):
            self.assertEqual(self.client.post("/api/v1/chat").status_code, 403)
            for status in (200, 200, 429):
                self.assertEqual(self.client.post("/api/v1/chat", headers={"X-APM-Session": "1"}).status_code, status)
        self.assertEqual(self.client.delete("/api/v1/access").status_code, 403)
        response = self.client.delete("/api/v1/access", headers={"X-APM-Session": "1"})
        self.assertIn("Max-Age=0", response.headers["Set-Cookie"])
        self.assertEqual(self.client.get("/api/v1/access").status_code, 401)

    def test_activity_renews_idle_session_beyond_a_week_and_passive_reads_do_not(self):
        now = 1_800_000_000
        headers = {"X-APM-Session": "1"}
        with patch("itsdangerous.TimestampSigner.get_timestamp") as signer_clock, patch("demo_access.time") as clock:
            signer_clock.return_value = clock.return_value = now
            self.assertEqual(self.client.post("/api/v1/access", headers=self.headers).status_code, 200)
            for activity in range(1, 44):
                signer_clock.return_value = clock.return_value = now + activity * (SESSION_SECONDS - 3600)
                state = self.client.get("/api/v1/access")
                self.assertEqual(state.json["expiresIn"], 3600)
                self.assertNotIn("Set-Cookie", state.headers)
                renewed = self.client.post("/api/v1/access/activity", headers=headers)
                self.assertEqual(renewed.json["expiresIn"], SESSION_SECONDS)
                self.assertIn(f"Max-Age={SESSION_SECONDS}", renewed.headers["Set-Cookie"])
            self.assertGreater(clock.return_value - now, 7 * 24 * 60 * 60)
            signer_clock.return_value = clock.return_value = now + 43 * (SESSION_SECONDS - 3600) + SESSION_SECONDS
            self.assertEqual(self.client.get("/api/v1/access").status_code, 401)
            self.assertEqual(self.client.post("/api/v1/access/activity", headers=headers).status_code, 401)

    def test_idle_boundary_is_exactly_five_hours(self):
        now = 1_800_000_000
        with patch("itsdangerous.TimestampSigner.get_timestamp") as signer_clock, patch("demo_access.time") as clock:
            signer_clock.return_value = clock.return_value = now
            self.client.post("/api/v1/access", headers=self.headers)
            signer_clock.return_value = clock.return_value = now + 17999
            self.assertEqual(self.client.get("/api/v1/access").json["expiresIn"], 1)
            for elapsed in (18000, 18001):
                signer_clock.return_value = clock.return_value = now + elapsed
                self.assertEqual(self.client.get("/api/v1/access").status_code, 401)

    def test_renewal_requires_cookie_and_code_rotation_invalidates_cookie(self):
        headers = {"X-APM-Session": "1", **self.headers}
        self.assertEqual(self.client.post("/api/v1/access/activity", headers=headers).status_code, 401)
        self.client.post("/api/v1/access", headers=self.headers)
        self.assertEqual(self.client.post("/api/v1/access/activity").status_code, 403)
        replacement = DemoAccess("new-test-only-access-code-012345", chat_per_peer=2, chat_total=3)
        with patch.dict(app.extensions, {"apm_demo_access": replacement}):
            self.assertEqual(self.client.get("/api/v1/access").status_code, 401)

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
