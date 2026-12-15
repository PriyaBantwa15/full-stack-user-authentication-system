import math
import time
from collections import defaultdict, deque
from threading import Lock

from app.core.exceptions import RateLimitError


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter for brute-force protection.

    Tracks failed attempts per key (e.g., client IP and normalized email) within a
    configurable rolling time window. Can be swapped with a Redis-backed implementation
    without changing callers.
    """

    def __init__(self, max_attempts: int = 5, window_seconds: int = 300) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, queue: deque[float], now: float) -> None:
        cutoff = now - self.window_seconds
        while queue and queue[0] <= cutoff:
            queue.popleft()

    def check_allowed(self, *keys: str) -> None:
        """Raise RateLimitError if any key has reached max_attempts in the active window."""
        now = time.monotonic()
        with self._lock:
            for key in keys:
                queue = self._attempts[key]
                self._prune(queue, now)
                if len(queue) >= self.max_attempts:
                    retry_after = max(1, math.ceil(self.window_seconds - (now - queue[0])))
                    raise RateLimitError(retry_after=retry_after)

    def record_failure(self, *keys: str) -> None:
        """Record a failed attempt for each provided key."""
        now = time.monotonic()
        with self._lock:
            for key in keys:
                queue = self._attempts[key]
                self._prune(queue, now)
                queue.append(now)

    def reset(self, *keys: str) -> None:
        """Clear recorded failures for keys (e.g., on successful login)."""
        with self._lock:
            for key in keys:
                self._attempts.pop(key, None)

    def clear_all(self) -> None:
        """Reset all tracked keys (useful for tests)."""
        with self._lock:
            self._attempts.clear()
