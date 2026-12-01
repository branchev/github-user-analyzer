import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.core import rate_limiter
from app.core.exceptions import RateLimitExceededError
from app.core.rate_limiter import RollingWindowRateLimiter


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Mock:

    monotonic = Mock(return_value=100.0)

    monkeypatch.setattr(
        rate_limiter,
        'time',
        SimpleNamespace(monotonic=monotonic),
    )

    return monotonic


class TestRollingWindowRateLimiter:

    @pytest.mark.parametrize(
        ('limit', 'window_seconds'),
        [
            (0, 60),
            (-1, 60),
            (10, 0),
            (10, -1),
        ],
    )
    def test_invalid_configuration(
        self,
        limit: int,
        window_seconds: int,
    ) -> None:
        with pytest.raises(
            ValueError,
            match='Limit and window must be positive.',
        ):
            RollingWindowRateLimiter(limit, window_seconds)

    @pytest.mark.asyncio
    async def test_requests_within_limit(
        self,
        clock: Mock,
    ) -> None:
        limiter = RollingWindowRateLimiter(3, 60)

        for _ in range(3):
            assert await limiter.acquire() is None

    @pytest.mark.asyncio
    async def test_limit_exceeded(
        self,
        clock: Mock,
    ) -> None:
        limiter = RollingWindowRateLimiter(2, 60)

        await limiter.acquire()
        await limiter.acquire()

        with pytest.raises(RateLimitExceededError) as exc_info:
            await limiter.acquire()

        assert exc_info.value.retry_after == 60
        assert str(exc_info.value) == (
            'Rate limit exceeded. Retry after 60 seconds.'
        )

    @pytest.mark.asyncio
    async def test_retry_after_rounds_up(
        self,
        clock: Mock,
    ) -> None:
        limiter = RollingWindowRateLimiter(1, 60)

        await limiter.acquire()

        clock.return_value = 159.5

        with pytest.raises(RateLimitExceededError) as exc_info:
            await limiter.acquire()

        assert exc_info.value.retry_after == 1

    @pytest.mark.asyncio
    async def test_expired_window(
        self,
        clock: Mock,
    ) -> None:
        limiter = RollingWindowRateLimiter(2, 60)

        await limiter.acquire()
        await limiter.acquire()

        clock.return_value = 161.0

        await limiter.acquire()
        await limiter.acquire()

        with pytest.raises(RateLimitExceededError):
            await limiter.acquire()

    @pytest.mark.asyncio
    async def test_exact_window_boundary(
        self,
        clock: Mock,
    ) -> None:
        limiter = RollingWindowRateLimiter(1, 60)

        await limiter.acquire()

        clock.return_value = 159.999

        with pytest.raises(RateLimitExceededError):
            await limiter.acquire()

        clock.return_value = 160.0

        assert await limiter.acquire() is None

    @pytest.mark.asyncio
    async def test_rolling_window(
        self,
        clock: Mock,
    ) -> None:
        limiter = RollingWindowRateLimiter(2, 60)

        await limiter.acquire()

        clock.return_value = 130.0
        await limiter.acquire()

        clock.return_value = 160.0
        await limiter.acquire()

        with pytest.raises(RateLimitExceededError) as exc_info:
            await limiter.acquire()

        assert exc_info.value.retry_after == 30

        clock.return_value = 190.0

        assert await limiter.acquire() is None

    @pytest.mark.asyncio
    async def test_concurrent_requests(
        self,
        clock: Mock,
    ) -> None:
        limiter = RollingWindowRateLimiter(3, 60)

        results = await asyncio.gather(
            *(limiter.acquire() for _ in range(10)),
            return_exceptions=True,
        )

        successful = [
            result for result in results
            if result is None
        ]

        rejected = [
            result for result in results
            if isinstance(result, RateLimitExceededError)
        ]

        assert len(successful) == 3
        assert len(rejected) == 7
        assert all(error.retry_after == 60 for error in rejected)
