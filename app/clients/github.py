import math
import time

import httpx

from app.core.exceptions import (
    GitHubConnectionError,
    GitHubRateLimitError,
    GitHubResponseError,
    GitHubTimeoutError,
    GitHubUserNotFoundError,
)

from app.core.rate_limiter import RollingWindowRateLimiter


class GitHubAPIClient:
    """Asynchronous client for the GitHub REST API."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        rate_limiter: RollingWindowRateLimiter,
    ) -> None:
        self._client = client
        self._rate_limiter = rate_limiter

    async def _get(
        self,
        path: str,
        username: str,
        params: dict | None = None,
    ) -> httpx.Response:
        """Execute a rate-limited GET request."""
        await self._rate_limiter.acquire()

        try:
            response = await self._client.get(
                path,
                params=params,
            )
        except httpx.TimeoutException as exc:
            raise GitHubTimeoutError() from exc
        except httpx.RequestError as exc:
            raise GitHubConnectionError() from exc

        if self._is_rate_limited(response):
            raise GitHubRateLimitError(
                retry_after=self._get_retry_after(response),
            )

        if response.status_code == httpx.codes.NOT_FOUND:
            raise GitHubUserNotFoundError(username)

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise GitHubResponseError(
                status_code=response.status_code,
            ) from exc

        return response

    async def get_user(self, username: str) -> dict:
        """Retrieve a GitHub user by username."""
        response = await self._get(
            path=f'/users/{username}',
            username=username,
        )

        return response.json()

    async def get_user_repos(self, username: str) -> list[dict]:
        """Retrieve all public repositories of a GitHub user."""
        repositories = []
        page = 1

        while True:
            response = await self._get(
                path=f'/users/{username}/repos',
                username=username,
                params={'per_page': 100, 'page': page},
            )

            repositories.extend(response.json())

            if 'next' not in response.links:
                break

            page += 1

        return repositories

    @staticmethod
    def _is_rate_limited(response: httpx.Response) -> bool:
        if response.status_code == httpx.codes.TOO_MANY_REQUESTS:
            return True

        if response.status_code != httpx.codes.FORBIDDEN:
            return False

        return (
            response.headers.get('X-RateLimit-Remaining') == '0'
            or 'Retry-After' in response.headers
            or 'rate limit' in response.text.lower()
        )

    @staticmethod
    def _get_retry_after(response: httpx.Response) -> int | None:
        retry_after = response.headers.get('Retry-After')

        if retry_after is not None:
            try:
                return max(0, int(retry_after))
            except ValueError:
                pass

        remaining = response.headers.get('X-RateLimit-Remaining')
        reset = response.headers.get('X-RateLimit-Reset')
        if remaining == '0' and reset is not None:
            try:
                return max(0, math.ceil(int(reset) - time.time()))
            except ValueError:
                pass
        return None
