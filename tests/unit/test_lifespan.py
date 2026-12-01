from importlib import import_module
import httpx
import pytest
from fastapi import FastAPI
from pydantic import SecretStr

from app.core.config import Settings
from app.core.lifespan import lifespan
from app.core.rate_limiter import RollingWindowRateLimiter


lifespan_module = import_module('app.core.lifespan')


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    config = Settings(
        _env_file=None,
        github_api_base_url='https://api.github.com',
        github_api_token=None,
        github_api_timeout=15.0,
        github_rate_limit=60,
        github_rate_limit_window=3600,
        cors_allowed_origins=['http://localhost:4200'],
    )

    monkeypatch.setattr(
        lifespan_module,
        'Settings',
        lambda: config,
    )

    return config


@pytest.mark.asyncio
class TestLifespan:
    async def test_resource_initialization(
        self,
        settings: Settings,
    ) -> None:
        app = FastAPI()

        async with lifespan(app):
            client = app.state.http_client
            limiter = app.state.rate_limiter

            assert app.state.settings is settings
            assert isinstance(client, httpx.AsyncClient)
            assert isinstance(limiter, RollingWindowRateLimiter)
            assert not client.is_closed

            assert str(client.base_url).rstrip('/') == (
                settings.github_api_base_url
            )
            assert client.timeout.connect == 15.0
            assert client.timeout.read == 15.0
            assert client.timeout.write == 15.0
            assert client.timeout.pool == 15.0

    async def test_unauthenticated_headers(
        self,
        settings: Settings,
    ) -> None:
        app = FastAPI()

        async with lifespan(app):
            headers = app.state.http_client.headers

            assert headers['Accept'] == ('application/vnd.github+json')
            assert 'Authorization' not in headers

    async def test_authenticated_headers(
        self,
        settings: Settings,
    ) -> None:
        settings.github_api_token = SecretStr('test-token')

        app = FastAPI()

        async with lifespan(app):
            headers = app.state.http_client.headers

            assert headers['Authorization'] == 'Bearer test-token'
            assert headers['Accept'] == (
                'application/vnd.github+json'
            )

    async def test_client_closed_on_shutdown(
        self,
        settings: Settings,
    ) -> None:
        app = FastAPI()

        async with lifespan(app):
            client = app.state.http_client

            assert not client.is_closed
        assert client.is_closed

    async def test_client_closed_on_exception(
        self,
        settings: Settings,
    ) -> None:
        app = FastAPI()

        with pytest.raises(RuntimeError, match='Application error'):
            async with lifespan(app):
                client = app.state.http_client

                raise RuntimeError('Application error')

        assert client.is_closed

    async def test_resources_are_recreated(
        self,
        settings: Settings,
    ) -> None:
        app = FastAPI()

        async with lifespan(app):
            first_client = app.state.http_client
            first_limiter = app.state.rate_limiter

        async with lifespan(app):
            second_client = app.state.http_client
            second_limiter = app.state.rate_limiter
            assert first_client is not second_client
            assert first_limiter is not second_limiter
            assert first_client.is_closed
            assert not second_client.is_closed
        assert second_client.is_closed
