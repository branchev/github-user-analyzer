from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.core.config import Settings
from app.core.rate_limiter import RollingWindowRateLimiter


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()

    headers = {
        'Accept': 'application/vnd.github+json',
    }

    if settings.github_api_token:
        token = settings.github_api_token.get_secret_value()
        headers['Authorization'] = f'Bearer {token}'

    rate_limiter = RollingWindowRateLimiter(
        limit=settings.github_rate_limit,
        window_seconds=settings.github_rate_limit_window,
    )

    async with httpx.AsyncClient(
        base_url=settings.github_api_base_url,
        timeout=settings.github_api_timeout,
        headers=headers,
    ) as client:
        app.state.settings = settings
        app.state.http_client = client
        app.state.rate_limiter = rate_limiter
        yield
