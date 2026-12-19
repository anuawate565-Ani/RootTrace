from __future__ import annotations

import threading
import time


class CircuitBreaker:
    """In-memory circuit breaker: opens for cooldown_s after threshold consecutive failures."""

    def __init__(self, failure_threshold: int = 3, cooldown_seconds: float = 120.0) -> None:
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._failures = 0
        self._open_until: float = 0.0
        self._lock = threading.Lock()

    def allow_request(self, now: float | None = None) -> bool:
        ts = time.monotonic() if now is None else now
        with self._lock:
            return ts >= self._open_until

    def record_success(self) -> None:
        with self._lock:
            self._failures = 0
            self._open_until = 0.0

    def record_failure(self, now: float | None = None) -> None:
        ts = time.monotonic() if now is None else now
        with self._lock:
            self._failures += 1
            if self._failures >= self.failure_threshold:
                self._open_until = ts + self.cooldown_seconds
