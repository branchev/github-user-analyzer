from app.clients.github import GitHubAPIClient
from app.models.github_user import GitHubUser


class GitHubUserService:
    """Coordinate github user data retrieval and analysis"""

    def __init__(self, client: GitHubAPIClient) -> None:
        self._client = client

    async def get_user(self, username: str) -> GitHubUser:
        user_data = await self._client.get_user(username)
        repositories = await self._client.get_user_repos(username)

        return GitHubUser(
            username=user_data['login'],
            followers=user_data['followers'],
            repositories=repositories,
        )
