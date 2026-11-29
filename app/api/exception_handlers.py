from fastapi import Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import GitHubUserNotFoundError


async def github_user_not_found_handler(
    request: Request,
    exc: GitHubUserNotFoundError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'detail': str(exc)},
    )
