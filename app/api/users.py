from fastapi import APIRouter, Depends

from app.api.dependencies import (
    get_github_client,
    get_github_user_service,
)
from app.clients.github import GitHubAPIClient
from app.schemas.github_user import GitHubUserResponse
from app.services.github_user import GitHubUserService

router = APIRouter(
    prefix='/users',
    tags=['Users'],
)


@router.get(
    '/{username}',
    response_model=GitHubUserResponse,
    responses={
        404: {'description': 'GitHub user not found'},
        429: {'description': 'rate limit exceeded'},
    },
)
async def get_user(
    username: str,
    service: GitHubUserService = Depends(get_github_user_service),
) -> GitHubUserResponse:
    user = await service.get_user(username)

    return GitHubUserResponse(
        username=user.username,
        followers=user.followers,
        repositories=user.repositories,
        most_used_language=user.get_most_used_language(),
        technologies=user.get_all_technologies(),
        messages=user.get_messages(),
    )


@router.get(
    '/{username}/repos',
    responses={
        404: {'description': 'GitHub user not found'},
        429: {'description': 'rate limit exceeded'},
    },
)
async def get_user_repos(
    username: str,
    github: GitHubAPIClient = Depends(get_github_client),
) -> list[dict]:
    return await github.get_user_repos(username)
