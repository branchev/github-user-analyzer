from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.exception_handlers import (
    github_bad_gateway_handler,
    github_rate_limit_handler,
    github_timeout_handler,
    github_user_not_found_handler,
    rate_limit_exceeded_handler,
)

from app.core.config import Settings
from app.api.users import router as users_router
from app.core.exceptions import (
    GitHubConnectionError,
    GitHubRateLimitError,
    GitHubResponseError,
    GitHubTimeoutError,
    GitHubUserNotFoundError,
    RateLimitExceededError,
)
from app.core.lifespan import lifespan

app = FastAPI(
    title='GitHub User Analyzer',
    description='REST API for GitHub user and repository analytics.',
    version='0.1.0',
    lifespan=lifespan,
)

settings = Settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=False,
    allow_methods=['GET'],
    allow_headers=['*'],
    expose_headers=['Retry-After'],
)

app.add_exception_handler(
    GitHubUserNotFoundError,
    github_user_not_found_handler,
)

app.add_exception_handler(
    RateLimitExceededError,
    rate_limit_exceeded_handler,
)

app.add_exception_handler(
    GitHubRateLimitError,
    github_rate_limit_handler,
)

app.add_exception_handler(
    GitHubConnectionError,
    github_bad_gateway_handler,
)

app.add_exception_handler(
    GitHubResponseError,
    github_bad_gateway_handler,
)

app.add_exception_handler(
    GitHubTimeoutError,
    github_timeout_handler,
)

app.include_router(users_router, prefix='/api/v1')


@app.get('/health', tags=['Health'])
async def health_check() -> dict[str, str]:
    return {'status': 'ok'}
