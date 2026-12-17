"""Reviewer access and per-instance limits for the isolated demo."""

from collections import Counter
from hmac import compare_digest
from threading import Lock
from time import monotonic

from flask import request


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
        self.failed_attempts = MinuteLimit(per_peer=5, total=120)
        self.chat_requests = MinuteLimit(per_peer=chat_per_peer, total=chat_total)

    def check(self):
        if request.method == "OPTIONS" or request.endpoint == "health":
            return None
        peer = request.remote_addr or "unknown"
        supplied = request.headers.get("X-APM-Demo-Key", "")
        if not supplied:
            return {"code": "demo_access_required", "detail": "Masukkan kode reviewer yang valid."}, 401
        valid, retry = self.failed_attempts.check(
            peer, matches=lambda: compare_digest(supplied.encode("utf-8"), self.key)
        )
        if retry is not None:
            return rate_limited("Terlalu banyak percobaan kode. Coba lagi sebentar.", retry)
        if not valid:
            return {"code": "demo_access_required", "detail": "Masukkan kode reviewer yang valid."}, 401
        if request.method == "POST" and request.endpoint == "chatbot.chat":
            _, retry = self.chat_requests.check(peer)
            if retry is not None:
                return rate_limited("Batas permintaan AI Business Advisor tercapai. Coba lagi sebentar.", retry)
        return None
