from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict, deque
from datetime import UTC, datetime

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

logger = logging.getLogger("roottrace.ratelimit")


class InMemoryRateLimiter:
    """Thread-safe sliding-window rate limiter for single-process or fallback use."""

    def __init__(self, max_requests: int, window_seconds: float = 60.0) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        ts = time.monotonic() if now is None else now
        cutoff = ts - self.window_seconds
        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                return False
            bucket.append(ts)
            return True

    def clear(self) -> None:
        with self._lock:
            self._buckets.clear()


class DatabaseRateLimiter:
    """Cross-process database-backed fixed-window limiter with in-memory fallback.

    Uses the shared SQLAlchemy database (SQLite in dev, PostgreSQL in production)
    so multiple workers or server instances share request counts without introducing
    extra mandatory infrastructure. Falls back to InMemoryRateLimiter if the table
    is temporarily unavailable (logging only the error class, never user identifiers).
    """

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        max_requests: int,
        window_seconds: float = 60.0,
    ) -> None:
        self.session_factory = session_factory
        self.max_requests = max_requests
        self.window_seconds = max(1, int(window_seconds))
        self._fallback = InMemoryRateLimiter(
            max_requests=max_requests, window_seconds=float(self.window_seconds)
        )
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        from backend.app.db.models import RateLimitBucket

        epoch = int(time.time() if now is None else now)
        bucket_window = epoch - (epoch % self.window_seconds)
        # Lock locally to reduce write contention under SQLite concurrency.
        with self._lock:
            try:
                with self.session_factory() as db:
                    row = db.get(RateLimitBucket, key)
                    if row is None:
                        db.add(
                            RateLimitBucket(
                                key=key,
                                window_start=bucket_window,
                                count=1,
                                updated_at=datetime.now(UTC),
                            )
                        )
                        db.commit()
                        return True
                    if row.window_start < bucket_window:
                        row.window_start = bucket_window
                        row.count = 1
                        row.updated_at = datetime.now(UTC)
                        db.commit()
                        return True
                    if row.count >= self.max_requests:
                        return False
                    row.count += 1
                    row.updated_at = datetime.now(UTC)
                    db.commit()
                    return True
            except SQLAlchemyError as exc:
                logger.warning(
                    "rate_limiter_db_fallback",
                    extra={"error_type": type(exc).__name__},
                )
                return self._fallback.allow(key)
