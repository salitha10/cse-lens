"""A small, thread-safe minimum-interval limiter.

Celery runs the ingest queue with concurrency 1 (see docker-compose.yml), so a per-process
limiter is enough to keep CSE Lens to one request every `min_interval` seconds.
"""

import threading
import time
from collections.abc import Callable


class MinIntervalLimiter:
    def __init__(
        self,
        min_interval: float,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.min_interval = min_interval
        self._clock = clock
        self._sleep = sleep
        self._lock = threading.Lock()
        self._next_allowed = 0.0

    def wait(self) -> float:
        """Block until a request may go out. Returns the seconds waited."""
        with self._lock:
            now = self._clock()
            delay = max(0.0, self._next_allowed - now)
            if delay:
                self._sleep(delay)
            self._next_allowed = max(now, self._next_allowed) + self.min_interval
            return delay

    def push_back(self, seconds: float) -> None:
        """Hold off all requests for `seconds` (used when upstream says Retry-After)."""
        with self._lock:
            self._next_allowed = max(self._next_allowed, self._clock() + seconds)
