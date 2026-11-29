import httpx
from fastapi import APIRouter

from app.clients.github import GitHubAPIClient
from app.schemas.github_user import GitHubUserResponse
from app.services.github_user import GitHubUserService

router = APIRouter(
    prefix='/users',
    tags=['Users'],
)


@router.get(
    '/{username}', response_model=GitHubUserResponse,
    responses={
        404: {'description': 'GitHub user not found'},
    },
)
async def get_user(username: str) -> GitHubUserResponse:
    async with httpx.AsyncClient(timeout=10.0) as client:
        github = GitHubAPIClient(client)
        service = GitHubUserService(github)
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
    },
)
async def get_user_repos(username: str) -> list[dict]:
    """Retrieve all public repositories of a GitHub user."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        github = GitHubAPIClient(client)
        return await github.get_user_repos(username)
