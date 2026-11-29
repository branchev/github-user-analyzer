from fastapi import FastAPI

from app.api.exception_handlers import github_user_not_found_handler
from app.api.users import router as users_router
from app.core.exceptions import GitHubUserNotFoundError

app = FastAPI(
    title='GitHub User Analyzer',
    description='REST API for GitHub user and repository analytics.',
    version='0.1.0',
)

app.add_exception_handler(
    GitHubUserNotFoundError,
    github_user_not_found_handler,
)

app.include_router(users_router, prefix='/api/v1')


@app.get('/health', tags=['Health'])
async def health_check() -> dict[str, str]:
    return {'status': 'ok'}
