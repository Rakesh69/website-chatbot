from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Callable

from app.core.errors import RateLimited


class RateLimiter:
    """Sliding-window limiter kept in process memory.

    Good enough for one API instance. Run several and each keeps its own counts.
    """

    def __init__(
        self,
        window_seconds: float = 60.0,
        max_keys: int = 5000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.window = window_seconds
        self.max_keys = max_keys
        self._clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, now: float) -> None:
        if len(self._hits) <= self.max_keys:
            return
        stale = [
            key
            for key, bucket in self._hits.items()
            if not bucket or now - bucket[-1] > self.window
        ]
        for key in stale:
            self._hits.pop(key, None)

    def check(self, key: str, limit: int, message: str) -> None:
        now = self._clock()
        self._prune(now)
        bucket = self._hits[key]
        while bucket and now - bucket[0] > self.window:
            bucket.popleft()
        if len(bucket) >= limit:
            raise RateLimited(message)
        bucket.append(now)

    def reset(self) -> None:
        self._hits.clear()
