from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from importlib import import_module

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI

from app.core.config import Settings


lifespan_module = import_module('app.core.lifespan')


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        github_api_base_url='https://api.github.com',
        github_api_token=None,
        github_api_timeout=10.0,
        github_rate_limit=60,
        github_rate_limit_window=3600,
        cors_allowed_origins=['http://localhost:4200'],
    )


@pytest.fixture
def application(
    monkeypatch: pytest.MonkeyPatch,
    settings: Settings,
) -> FastAPI:
    """Provide the application with controlled settings."""
    monkeypatch.setattr(
        lifespan_module,
        'Settings',
        lambda: settings,
    )

    config_module = import_module('app.core.config')

    monkeypatch.setattr(
        config_module,
        'Settings',
        lambda: settings,
    )

    main_module = import_module('app.main')

    return main_module.app


@pytest_asyncio.fixture
async def api_client_factory(
    application: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[Callable]:
    """Create API clients with mocked upstream communication."""
    original_client = httpx.AsyncClient

    @asynccontextmanager
    async def create_client(
        handler: Callable[[httpx.Request], httpx.Response],
    ) -> AsyncIterator[httpx.AsyncClient]:

        def create_upstream_client(
            *args,
            **kwargs,
        ) -> httpx.AsyncClient:
            return original_client(
                *args,
                **kwargs,
                transport=httpx.MockTransport(handler),
            )

        monkeypatch.setattr(
            lifespan_module.httpx,
            'AsyncClient',
            create_upstream_client,
        )

        async with application.router.lifespan_context(application):
            async with original_client(
                transport=httpx.ASGITransport(app=application),
                base_url='http://testserver',
            ) as client:
                yield client

    yield create_client
