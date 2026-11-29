import httpx

from app.core.exceptions import GitHubUserNotFoundError


class GitHubAPIClient:
    """Asynchronous client for the GitHub REST API."""

    BASE_URL = 'https://api.github.com'

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def get_user(self, username: str) -> dict:
        response = await self._client.get(
            f'{self.BASE_URL}/users/{username}',
        )

        if response.status_code == httpx.codes.NOT_FOUND:
            raise GitHubUserNotFoundError(username)

        response.raise_for_status()

        return response.json()
