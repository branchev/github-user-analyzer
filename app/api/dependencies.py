import httpx
from fastapi import Depends, Request

from app.clients.github import GitHubAPIClient
from app.core.rate_limiter import RollingWindowRateLimiter
from app.services.github_user import GitHubUserService


def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


def get_rate_limiter(request: Request) -> RollingWindowRateLimiter:
    """Return the shared rate limiter."""
    return request.app.state.rate_limiter


def get_github_client(
    client: httpx.AsyncClient = Depends(get_http_client),
    rate_limiter: RollingWindowRateLimiter = Depends(get_rate_limiter),
) -> GitHubAPIClient:
    return GitHubAPIClient(
        client=client,
        rate_limiter=rate_limiter,
    )


def get_github_user_service(
    client: GitHubAPIClient = Depends(get_github_client),
) -> GitHubUserService:
    """Provide a GitHub user service."""
    return GitHubUserService(client)
