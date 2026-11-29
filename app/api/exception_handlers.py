from fastapi import Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    GitHubConnectionError,
    GitHubRateLimitError,
    GitHubResponseError,
    GitHubTimeoutError,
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


async def github_rate_limit_handler(
    request: Request,
    exc: GitHubRateLimitError,
) -> JSONResponse:
    headers = {}

    if exc.retry_after is not None:
        headers['Retry-After'] =str(exc.retry_after)

    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            'detail': str(exc),
            'retry_after': exc.retry_after,
        },
        headers=headers,
    )

async def github_bad_gateway_handler(
    request: Request,
    exc: GitHubConnectionError | GitHubResponseError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={'detail': str(exc)},
    )


async def github_timeout_handler(
    request: Request,
    exc: GitHubTimeoutError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        content={'detail': str(exc)},
    )
