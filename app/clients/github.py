import httpx

from app.core.exceptions import GitHubUserNotFoundError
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

        response = await self._client.get(
            path,
            params=params,
        )

        if response.status_code == httpx.codes.NOT_FOUND:
            raise GitHubUserNotFoundError(username)

        response.raise_for_status()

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
