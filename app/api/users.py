import httpx
from fastapi import APIRouter

from app.clients.github import GitHubAPIClient

router = APIRouter(
    prefix='/users',
    tags=['Users'],
)


@router.get('/{username}')
async def get_user(username: str) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        github = GitHubAPIClient(client)
        return await github.get_user(username)
