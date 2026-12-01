import pytest
from unittest.mock import AsyncMock, call
from app.clients.github import GitHubAPIClient
from app.core.exceptions import (
    GitHubConnectionError,
    GitHubRateLimitError,
    GitHubResponseError,
    GitHubTimeoutError,
    GitHubUserNotFoundError,
    RateLimitExceededError,
)
from app.models.github_user import GitHubUser
from app.services.github_user import GitHubUserService


@pytest.fixture
def client() -> AsyncMock:
    return AsyncMock(spec=GitHubAPIClient)


@pytest.fixture
def service(client: AsyncMock) -> GitHubUserService:
    """Provide an isolated GitHub user service."""
    return GitHubUserService(client)


@pytest.mark.asyncio
class TestGitHubUserService:
    async def test_get_user(
        self,
        service: GitHubUserService,
        client: AsyncMock,
    ) -> None:
        repositories = [
            {'name': 'repo-one', 'language': 'Python'},
            {'name': 'repo-two', 'language': 'Go'},
            {'name': 'repo-three', 'language': 'Python'},
        ]

        client.get_user.return_value = {
            'login': 'test-user',
            'followers': 10,
        }
        client.get_user_repos.return_value = repositories

        user = await service.get_user('test-user')

        assert isinstance(user, GitHubUser)
        assert user.username == 'test-user'
        assert user.followers == 10
        assert user.repositories == repositories
        assert user.get_most_used_language() == 'Python'
        assert user.get_all_technologies() == ['Go', 'Python']
        assert user.get_messages() == []

        client.get_user.assert_awaited_once_with('test-user')
        client.get_user_repos.assert_awaited_once_with('test-user')

        assert client.mock_calls == [
            call.get_user('test-user'),
            call.get_user_repos('test-user'),
        ]

    async def test_uses_username_from_github(
        self,
        service: GitHubUserService,
        client: AsyncMock,
    ) -> None:
        client.get_user.return_value = {
            'login': 'TestUser',
            'followers': 5,
        }
        client.get_user_repos.return_value = []

        user = await service.get_user('testuser')

        assert user.username == 'TestUser'

        client.get_user.assert_awaited_once_with('testuser')
        client.get_user_repos.assert_awaited_once_with('testuser')

    async def test_user_without_followers_or_repositories(
        self,
        service: GitHubUserService,
        client: AsyncMock,
    ) -> None:
        client.get_user.return_value = {
            'login': 'test-user',
            'followers': 0,
        }
        client.get_user_repos.return_value = []

        user = await service.get_user('test-user')

        assert user.followers == 0
        assert user.repositories == []
        assert user.get_most_used_language() is None
        assert user.get_all_technologies() == []
        assert user.get_messages() == [
            'This user has no followers.',
            'This user has no public repositories.',
        ]

    @pytest.mark.parametrize(
        'error',
        [
            GitHubUserNotFoundError('test-user'),
            GitHubRateLimitError(60),
            RateLimitExceededError(60),
            GitHubConnectionError(),
            GitHubTimeoutError(),
            GitHubResponseError(500),
        ],
    )
    async def test_user_retrieval_error(
        self,
        service: GitHubUserService,
        client: AsyncMock,
        error: Exception,
    ) -> None:
        client.get_user.side_effect = error

        with pytest.raises(type(error)) as exc_info:
            await service.get_user('test-user')
        assert exc_info.value is error
        client.get_user.assert_awaited_once_with('test-user')
        client.get_user_repos.assert_not_awaited()

    @pytest.mark.parametrize(
        'error',
        [
            GitHubUserNotFoundError('test-user'),
            GitHubRateLimitError(60),
            RateLimitExceededError(60),
            GitHubConnectionError(),
            GitHubTimeoutError(),
            GitHubResponseError(500),
        ],
    )
    async def test_repository_retrieval_error(
        self,
        service: GitHubUserService,
        client: AsyncMock,
        error: Exception,
    ) -> None:
        client.get_user.return_value = {
            'login': 'test-user',
            'followers': 10,
        }
        client.get_user_repos.side_effect = error

        with pytest.raises(type(error)) as exc_info:
            await service.get_user('test-user')
        assert exc_info.value is error

        client.get_user.assert_awaited_once_with('test-user')
        client.get_user_repos.assert_awaited_once_with('test-user')
