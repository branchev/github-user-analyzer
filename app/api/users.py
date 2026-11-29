import httpx
from fastapi import APIRouter

from app.clients.github import GitHubAPIClient

router = APIRouter(
    prefix='/users',
    tags=['Users'],
)


@router.get('/{username}', responses={
    404: {'description': 'github user not found'}
})
async def get_user(username: str) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        github = GitHubAPIClient(client)
        return await github.get_user(username)


@router.get(
    '/{username}/repos',
    responses={404: {'description': 'GitHub user not found'}},
)
async def get_user_repos(username: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        github = GitHubAPIClient(client)
        return await github.get_user_repos(username)
