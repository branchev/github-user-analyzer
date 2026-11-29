import asyncio
import math
import time
from collections import deque

from app.core.exceptions import RateLimitExceededError


class RollingWindowRateLimiter:
    def __init__(self, limit: int, window_seconds: int) -> None:
        if limit <= 0 or window_seconds <= 0:
            raise ValueError('Limit and window must be positive.')

        self._limit = limit
        self._window_seconds = window_seconds
        self._timestamps: deque[float] = deque()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Acquire permission to execute a request."""
        async with self._lock:
            now = time.monotonic()
            cutoff = now - self._window_seconds

            while self._timestamps and self._timestamps[0] <= cutoff:
                self._timestamps.popleft()

            if len(self._timestamps) >= self._limit:
                retry_after = math.ceil(
                    self._timestamps[0] + self._window_seconds - now
                )
                raise RateLimitExceededError(retry_after)

            self._timestamps.append(now)
