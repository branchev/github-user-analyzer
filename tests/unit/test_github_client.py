from collections.abc import AsyncIterator, Callable
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
import pytest_asyncio

from app.clients import github
from app.clients.github import GitHubAPIClient
from app.core.exceptions import (
    GitHubConnectionError,
    GitHubRateLimitError,
    GitHubResponseError,
    GitHubTimeoutError,
    GitHubUserNotFoundError,
    RateLimitExceededError,
)
from app.core.rate_limiter import RollingWindowRateLimiter


@pytest_asyncio.fixture
async def client_factory() -> AsyncIterator[Callable]:
    clients: list[httpx.AsyncClient] = []

    def create_client(
        handler: Callable[[httpx.Request], httpx.Response],
        limit: int = 60,
    ) -> GitHubAPIClient:
        client = httpx.AsyncClient(
            base_url='https://api.github.com',
            transport=httpx.MockTransport(handler),
        )
        clients.append(client)

        return GitHubAPIClient(
            client=client,
            rate_limiter=RollingWindowRateLimiter(limit, 3600),
        )
    yield create_client

    for client in clients:
        await client.aclose()


@pytest.mark.asyncio
class TestGitHubAPIClient:

    async def test_get_user(self, client_factory: Callable) -> None:
        payload = {
            'login': 'test-user',
            'followers': 10,
        }

        def handler(request: httpx.Request) -> httpx.Response:
            assert request.method == 'GET'
            assert request.url.path == '/users/test-user'

            return httpx.Response(200, json=payload)

        client = client_factory(handler)
        assert await client.get_user('test-user') == payload

    async def test_get_user_repos(
        self,
        client_factory: Callable,
    ) -> None:
        repositories = [
            {'name': 'repo-one', 'language': 'Python'},
            {'name': 'repo-two', 'language': None},
        ]

        def handler(request: httpx.Request) -> httpx.Response:
            assert request.method == 'GET'
            assert request.url.path == '/users/test-user/repos'
            assert request.url.params['per_page'] == '100'
            assert request.url.params['page'] == '1'
            return httpx.Response(200, json=repositories)

        client = client_factory(handler)
        assert await client.get_user_repos('test-user') == repositories

    async def test_empty_repositories(
        self,
        client_factory: Callable,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json=[])
        client = client_factory(handler)
        assert await client.get_user_repos('test-user') == []

    async def test_repository_pagination(
        self,
        client_factory: Callable,
    ) -> None:
        requested_pages: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            page = request.url.params['page']
            requested_pages.append(page)

            assert request.url.params['per_page'] == '100'

            if page == '1':
                return httpx.Response(
                    200,
                    json=[{'name': 'repo-one'}],
                    headers={
                        'Link': (
                            '<https://api.github.com/users/'
                            'test-user/repos?page=2>; rel="next"'
                        ),
                    },
                )

            assert page == '2'

            return httpx.Response(
                200,
                json=[{'name': 'repo-two'}],
            )

        client = client_factory(handler)

        repositories = await client.get_user_repos('test-user')

        assert repositories == [
            {'name': 'repo-one'},
            {'name': 'repo-two'},
        ]
        assert requested_pages == ['1', '2']

    async def test_user_not_found(
        self,
        client_factory: Callable,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(404)
        client = client_factory(handler)
        with pytest.raises(GitHubUserNotFoundError) as exc_info:
            await client.get_user('missing-user')

        assert exc_info.value.username == 'missing-user'
        assert str(exc_info.value) == (
            "GitHub user 'missing-user' not found."
        )

    async def test_request_timeout(
        self,
        client_factory: Callable,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout(
                'Request timed out',
                request=request,
            )

        client = client_factory(handler)

        with pytest.raises(GitHubTimeoutError) as exc_info:
            await client.get_user('test-user')

        assert isinstance(exc_info.value.__cause__, httpx.ReadTimeout)

    async def test_connection_error(
        self,
        client_factory: Callable,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError(
                'Connection failed',
                request=request,
            )

        client = client_factory(handler)

        with pytest.raises(GitHubConnectionError) as exc_info:
            await client.get_user('test-user')

        assert isinstance(exc_info.value.__cause__, httpx.ConnectError)

    @pytest.mark.parametrize('status_code', [401, 403, 500, 503])
    async def test_unexpected_status_code(
        self,
        client_factory: Callable,
        status_code: int,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code)

        client = client_factory(handler)

        with pytest.raises(GitHubResponseError) as exc_info:
            await client.get_user('test-user')

        assert exc_info.value.status_code == status_code
        assert isinstance(
            exc_info.value.__cause__,
            httpx.HTTPStatusError,
        )

    @pytest.mark.parametrize(
        ('status_code', 'headers', 'message', 'expected'),
        [
            (429, {'Retry-After': '60'}, '', 60),
            (429, {'Retry-After': '0'}, '', 0),
            (429, {'Retry-After': '-10'}, '', 0),
            (429, {'Retry-After': 'invalid'}, '', None),
            (429, {}, '', None),
            (403, {'Retry-After': '30'}, '', 30),
            (403, {'X-RateLimit-Remaining': '0'}, '', None),
            (403, {}, 'API rate limit exceeded', None),
            (403, {}, 'Secondary RATE LIMIT exceeded', None),
        ],
    )
    async def test_github_rate_limit(
        self,
        client_factory: Callable,
        status_code: int,
        headers: dict[str, str],
        message: str,
        expected: int | None,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                status_code,
                headers=headers,
                text=message,
            )

        client = client_factory(handler)

        with pytest.raises(GitHubRateLimitError) as exc_info:
            await client.get_user('test-user')

        assert exc_info.value.retry_after == expected

    @pytest.mark.parametrize(
        ('reset', 'expected'),
        [
            ('1060', 60),
            ('1001', 1),
            ('990', 0),
            ('invalid', None),
        ],
    )
    async def test_rate_limit_reset(
        self,
        client_factory: Callable,
        monkeypatch: pytest.MonkeyPatch,
        reset: str,
        expected: int | None,
    ) -> None:
        monkeypatch.setattr(
            github,
            'time',
            SimpleNamespace(time=Mock(return_value=1000.5)),
        )

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                403,
                headers={
                    'X-RateLimit-Remaining': '0',
                    'X-RateLimit-Reset': reset,
                },
            )

        client = client_factory(handler)

        with pytest.raises(GitHubRateLimitError) as exc_info:
            await client.get_user('test-user')

        assert exc_info.value.retry_after == expected

    async def test_invalid_retry_after_falls_back_to_reset(
        self,
        client_factory: Callable,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(
            github,
            'time',
            SimpleNamespace(time=Mock(return_value=1000.0)),
        )

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                429,
                headers={
                    'Retry-After': 'invalid',
                    'X-RateLimit-Remaining': '0',
                    'X-RateLimit-Reset': '1030',
                },
            )

        client = client_factory(handler)

        with pytest.raises(GitHubRateLimitError) as exc_info:
            await client.get_user('test-user')

        assert exc_info.value.retry_after == 30

    async def test_retry_after_takes_precedence(
        self,
        client_factory: Callable,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                429,
                headers={
                    'Retry-After': '15',
                    'X-RateLimit-Remaining': '0',
                    'X-RateLimit-Reset': 'invalid',
                },
            )

        client = client_factory(handler)

        with pytest.raises(GitHubRateLimitError) as exc_info:
            await client.get_user('test-user')

        assert exc_info.value.retry_after == 15

    async def test_local_rate_limit_prevents_http_request(
        self,
        client_factory: Callable,
    ) -> None:
        handler = Mock(
            return_value=httpx.Response(
                200,
                json={'login': 'test-user'},
            ),
        )

        client = client_factory(handler, limit=1)

        await client.get_user('test-user')

        with pytest.raises(RateLimitExceededError):
            await client.get_user('test-user')

        assert handler.call_count == 1

    async def test_pagination_respects_local_rate_limit(
        self,
        client_factory: Callable,
    ) -> None:
        handler = Mock(
            return_value=httpx.Response(
                200,
                json=[{'name': 'repo-one'}],
                headers={
                    'Link': (
                        '<https://api.github.com/users/'
                        'test-user/repos?page=2>; rel="next"'
                    ),
                },
            ),
        )

        client = client_factory(handler, limit=1)
        with pytest.raises(RateLimitExceededError):
            await client.get_user_repos('test-user')
        assert handler.call_count == 1
