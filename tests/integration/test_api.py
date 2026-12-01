from collections.abc import Callable
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest

from app.core import rate_limiter
from app.core.config import Settings


@pytest.mark.asyncio
class TestAPI:
    async def test_health(
        self,
        api_client_factory: Callable,
    ) -> None:
        handler = Mock(
            side_effect=AssertionError('Unexpected upstream request'),
        )

        async with api_client_factory(handler) as client:
            response = await client.get('/health')

        assert response.status_code == 200
        assert response.json() == {'status': 'ok'}
        handler.assert_not_called()

    async def test_get_user(
        self,
        api_client_factory: Callable,
    ) -> None:
        requested_paths: list[str] = []

        repositories = [
            {
                'name': 'repo-one',
                'html_url': 'https://github.com/test-user/repo-one',
                'language': 'Python',
                'private': False,
            },
            {
                'name': 'repo-two',
                'html_url': 'https://github.com/test-user/repo-two',
                'language': 'Go',
            },
            {
                'name': 'repo-three',
                'html_url': 'https://github.com/test-user/repo-three',
                'language': 'Python',
            },
        ]

        def handler(request: httpx.Request) -> httpx.Response:
            requested_paths.append(request.url.path)

            if request.url.path == '/users/test-user':
                return httpx.Response(
                    200,
                    json={'login': 'test-user', 'followers': 10},
                )

            assert request.url.path == '/users/test-user/repos'

            return httpx.Response(200, json=repositories)

        async with api_client_factory(handler) as client:
            response = await client.get('/api/v1/users/test-user')

        assert response.status_code == 200
        assert response.json() == {
            'username': 'test-user',
            'followers': 10,
            'repositories': [
                {
                    'name': repository['name'],
                    'html_url': repository['html_url'],
                    'language': repository['language'],
                }
                for repository in repositories
            ],
            'most_used_language': 'Python',
            'technologies': ['Go', 'Python'],
            'messages': [],
        }

        assert requested_paths == [
            '/users/test-user',
            '/users/test-user/repos',
        ]

    async def test_user_without_followers_or_repositories(
        self,
        api_client_factory: Callable,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == '/users/test-user':
                return httpx.Response(
                    200,
                    json={'login': 'test-user', 'followers': 0},
                )

            return httpx.Response(200, json=[])

        async with api_client_factory(handler) as client:
            response = await client.get('/api/v1/users/test-user')

        assert response.status_code == 200
        assert response.json() == {
            'username': 'test-user',
            'followers': 0,
            'repositories': [],
            'most_used_language': None,
            'technologies': [],
            'messages': [
                'This user has no followers.',
                'This user has no public repositories.',
            ],
        }

    async def test_user_without_repository_languages(
        self,
        api_client_factory: Callable,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == '/users/test-user':
                return httpx.Response(
                    200,
                    json={'login': 'test-user', 'followers': 5},
                )

            return httpx.Response(
                200,
                json=[
                    {
                        'name': 'repo-one',
                        'html_url': (
                            'https://github.com/test-user/repo-one'
                        ),
                        'language': None,
                    },
                ],
            )

        async with api_client_factory(handler) as client:
            response = await client.get('/api/v1/users/test-user')

        assert response.status_code == 200

        data = response.json()

        assert data['most_used_language'] is None
        assert data['technologies'] == []
        assert data['repositories'][0]['language'] is None
        assert data['messages'] == [
            'No repository languages could be identified.',
        ]

    async def test_get_user_repositories(
        self,
        api_client_factory: Callable,
    ) -> None:
        repositories = [
            {
                'name': 'repo-one',
                'language': 'Python',
                'private': False,
            },
        ]

        def handler(request: httpx.Request) -> httpx.Response:
            assert request.url.path == '/users/test-user/repos'

            return httpx.Response(200, json=repositories)

        async with api_client_factory(handler) as client:
            response = await client.get(
                '/api/v1/users/test-user/repos',
            )

        assert response.status_code == 200
        assert response.json() == repositories

    async def test_user_not_found(
        self,
        api_client_factory: Callable,
    ) -> None:
        handler = Mock(return_value=httpx.Response(404))

        async with api_client_factory(handler) as client:
            response = await client.get(
                '/api/v1/users/missing-user',
            )

        assert response.status_code == 404
        assert response.json() == {
            'detail': "GitHub user 'missing-user' not found.",
        }
        assert handler.call_count == 1

    async def test_local_rate_limit(
        self,
        api_client_factory: Callable,
        settings: Settings,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        settings.github_rate_limit = 1

        monkeypatch.setattr(
            rate_limiter,
            'time',
            SimpleNamespace(
                monotonic=Mock(return_value=100.0),
            ),
        )

        handler = Mock(
            return_value=httpx.Response(
                200,
                json={'login': 'test-user', 'followers': 10},
            ),
        )

        async with api_client_factory(handler) as client:
            response = await client.get('/api/v1/users/test-user')

        assert response.status_code == 429
        assert response.headers['Retry-After'] == '3600'
        assert response.json() == {
            'detail': (
                'Rate limit exceeded. Retry after 3600 seconds.'
            ),
            'retry_after': 3600,
        }
        assert handler.call_count == 1

    @pytest.mark.parametrize(
        ('headers', 'retry_after'),
        [
            ({'Retry-After': '60'}, 60),
            ({'Retry-After': '0'}, 0),
            ({}, None),
        ],
    )
    async def test_github_rate_limit(
        self,
        api_client_factory: Callable,
        headers: dict[str, str],
        retry_after: int | None,
    ) -> None:
        handler = Mock(
            return_value=httpx.Response(429, headers=headers),
        )

        async with api_client_factory(handler) as client:
            response = await client.get('/api/v1/users/test-user')

        assert response.status_code == 429
        assert response.json() == {
            'detail': 'GitHub API rate limit exceeded.',
            'retry_after': retry_after,
        }

        if retry_after is None:
            assert 'Retry-After' not in response.headers
        else:
            assert response.headers['Retry-After'] == str(retry_after)

    async def test_github_unexpected_status(
        self,
        api_client_factory: Callable,
    ) -> None:
        handler = Mock(return_value=httpx.Response(500))

        async with api_client_factory(handler) as client:
            response = await client.get('/api/v1/users/test-user')

        assert response.status_code == 502
        assert response.json() == {
            'detail': 'GitHub API returned unexpected status 500.',
        }

    async def test_github_connection_error(
        self,
        api_client_factory: Callable,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError(
                'Connection failed',
                request=request,
            )

        async with api_client_factory(handler) as client:
            response = await client.get('/api/v1/users/test-user')

        assert response.status_code == 502
        assert response.json() == {
            'detail': 'Unable to communicate with GitHub API.',
        }

    async def test_github_timeout(
        self,
        api_client_factory: Callable,
    ) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout(
                'Request timed out',
                request=request,
            )

        async with api_client_factory(handler) as client:
            response = await client.get('/api/v1/users/test-user')

        assert response.status_code == 504
        assert response.json() == {
            'detail': 'GitHub API request timed out.',
        }

    async def test_allowed_cors_origin(
        self,
        api_client_factory: Callable,
    ) -> None:
        handler = Mock()

        async with api_client_factory(handler) as client:
            response = await client.get(
                '/health',
                headers={'Origin': 'http://localhost:4200'},
            )

        assert response.status_code == 200
        assert response.headers['Access-Control-Allow-Origin'] == (
            'http://localhost:4200'
        )
        assert 'Retry-After' in response.headers[
            'Access-Control-Expose-Headers'
        ]

    async def test_disallowed_cors_origin(
        self,
        api_client_factory: Callable,
    ) -> None:
        handler = Mock()

        async with api_client_factory(handler) as client:
            response = await client.get(
                '/health',
                headers={'Origin': 'https://untrusted.example.com'},
            )

        assert response.status_code == 200
        assert 'Access-Control-Allow-Origin' not in response.headers

    async def test_cors_preflight(
        self,
        api_client_factory: Callable,
    ) -> None:
        handler = Mock()

        async with api_client_factory(handler) as client:
            response = await client.options(
                '/api/v1/users/test-user',
                headers={
                    'Origin': 'http://localhost:4200',
                    'Access-Control-Request-Method': 'GET',
                },
            )

        assert response.status_code == 200
        assert response.headers['Access-Control-Allow-Origin'] == (
            'http://localhost:4200'
        )
        assert 'GET' in response.headers[
            'Access-Control-Allow-Methods'
        ]
        handler.assert_not_called()