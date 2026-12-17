"""Reviewer access and per-instance limits for the isolated demo."""

from collections import Counter
from hmac import compare_digest
from secrets import token_urlsafe
from threading import Lock
from time import monotonic, time

from flask import g, request
from itsdangerous import BadData, URLSafeTimedSerializer


SESSION_COOKIE = "apm_access"
SESSION_SECONDS = 5 * 60 * 60
SESSION_PATH = "/api/v1"


class MinuteLimit:
    def __init__(self, per_peer, total):
        self.per_peer = per_peer
        self.total = total
        self.lock = Lock()
        self.window = None
        self.counts = Counter()
        self.used = 0

    def check(self, peer, *, matches=None):
        with self.lock:
            minute, elapsed = divmod(int(monotonic()), 60)
            if minute != self.window:
                self.window = minute
                self.counts.clear()
                self.used = 0
            if self.used >= self.total or self.counts[peer] >= self.per_peer:
                return False, 60 - elapsed
            if matches is not None and matches():
                return True, None
            self.counts[peer] += 1
            self.used += 1
            return matches is None, None


def rate_limited(message, retry_after):
    return {"detail": message}, 429, {"Retry-After": str(retry_after)}


class DemoAccess:
    def __init__(self, key, *, chat_per_peer, chat_total):
        if len(key) < 24 or not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
            raise RuntimeError("Set APM_DEMO_ACCESS_KEY to a random, non-whitespace ASCII code of at least 24 characters.")
        self.key = key.encode("ascii")
        self.sessions = URLSafeTimedSerializer(self.key, salt="apm-access-session-v1")
        self.failed_attempts = MinuteLimit(per_peer=5, total=120)
        self.chat_requests = MinuteLimit(per_peer=chat_per_peer, total=chat_total)

    def check(self):
        if request.method == "OPTIONS" or request.endpoint == "health":
            return None
        if request.endpoint == "end_reviewer_session":
            return self.check_session_action()
        peer = request.remote_addr or "unknown"
        if request.endpoint == "start_reviewer_session" or (
            request.endpoint != "renew_reviewer_session" and request.headers.get("X-APM-Demo-Key")
        ):
            failure = self.check_code(peer)
            if failure is not None:
                return failure
        else:
            try:
                _, issued_at = self.sessions.loads(
                    request.cookies.get(SESSION_COOKIE, ""), max_age=SESSION_SECONDS, return_timestamp=True
                )
            except BadData:
                return self.access_required()
            g.apm_session_seconds = max(0, int(issued_at.timestamp()) + SESSION_SECONDS - int(time()))
            if not g.apm_session_seconds:
                return self.access_required()
            if request.method not in ("GET", "HEAD"):
                failure = self.check_session_action()
                if failure is not None:
                    return failure
        if request.method == "POST" and request.endpoint == "chatbot.chat":
            _, retry = self.chat_requests.check(peer)
            if retry is not None:
                return rate_limited("Batas permintaan AI Business Advisor tercapai. Coba lagi sebentar.", retry)
        return None

    def check_code(self, peer):
        supplied = request.headers.get("X-APM-Demo-Key", "")
        if not supplied:
            return self.access_required()
        valid, retry = self.failed_attempts.check(
            peer, matches=lambda: compare_digest(supplied.encode("utf-8"), self.key)
        )
        if retry is not None:
            return rate_limited("Terlalu banyak percobaan kode. Coba lagi sebentar.", retry)
        return None if valid else self.access_required()

    @staticmethod
    def access_required():
        return {"code": "demo_access_required", "detail": "Masukkan kode akses yang valid."}, 401

    @staticmethod
    def check_session_action():
        if request.headers.get("X-APM-Session") != "1":
            return {"detail": "Permintaan sesi tidak valid."}, 403

    def issue_session(self):
        return self.sessions.dumps(token_urlsafe(24))
