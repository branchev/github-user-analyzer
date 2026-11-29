from fastapi import Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    GitHubUserNotFoundError,
    RateLimitExceededError,
)


async def github_user_not_found_handler(
    request: Request,
    exc: GitHubUserNotFoundError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'detail': str(exc)},
    )


async def rate_limit_exceeded_handler(
    request: Request,
    exc: RateLimitExceededError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            'detail': str(exc),
            'retry_after': exc.retry_after,
        },
        headers={
            'Retry-After': str(exc.retry_after),
        },
    )