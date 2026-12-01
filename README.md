# GitHub User Analyzer

A REST API built with FastAPI for analyzing GitHub users, public repositories, and programming language usage.

## Features

- Retrieve GitHub user information and follower count.
- Retrieve all public repositories using pagination.
- Identify the most frequently used programming language.
- List unique programming languages across repositories.
- Provide informative messages for missing user data.
- Support asynchronous communication with the GitHub REST API.
- Enforce configurable rolling window rate limiting.
- Support optional GitHub API authentication.
- Handle GitHub API errors and request timeouts.
- Support cross-origin requests for frontend integration.

## Tech Stack

- Python 3.11
- FastAPI
- Uvicorn
- HTTPX
- Pydantic
- Pydantic Settings
- Pytest
- Pytest Asyncio
- Pytest Cov

## Getting Started

### Prerequisites

- Python 3.11
- pip
- Git

### Installation

Clone the repository:

```bash
git clone git@github.com:branchev/github-user-analyzer.git
cd github-user-analyzer
```

Create and activate a virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

Install the project dependencies:

```bash
python -m pip install -r requirements.txt
```

### Configuration

Application settings are managed using Pydantic Settings and can be configured through environment variables or a local `.env` file.

Create a local configuration file:

```bash
cp .env.example .env
```

| Variable | Default | Description |
| --- | --- | --- |
| `GITHUB_API_BASE_URL` | `https://api.github.com` | GitHub REST API base URL. |
| `GITHUB_API_TOKEN` | Empty | Optional GitHub personal access token. |
| `GITHUB_API_TIMEOUT` | `10` | HTTP request timeout in seconds. |
| `GITHUB_RATE_LIMIT` | `60` | Maximum outgoing requests per rate limit window. |
| `GITHUB_RATE_LIMIT_WINDOW` | `3600` | Rate limit window duration in seconds. |
| `CORS_ALLOWED_ORIGINS` | `["http://localhost:4200"]` | Allowed frontend origins. |

All settings have default values, allowing the application to start without a `.env` file.

The `.env` file is excluded from version control to prevent accidental exposure of sensitive credentials.

### Running the Application

Start the development server:

```bash
uvicorn app.main:app --reload
```

The application will be available at:

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/health` | Application health check. |
| GET | `/api/v1/users/{username}` | Retrieve and analyze a GitHub user. |
| GET | `/api/v1/users/{username}/repos` | Retrieve all public repositories. |

### Health Check

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
    "status": "ok"
}
```

### GitHub User Analysis

```bash
curl http://localhost:8000/api/v1/users/branchev
```

Example response (illustrative data):

```json
{
    "username": "branchev",
    "followers": 5,
    "repositories": [
        {
            "name": "github-user-analyzer",
            "html_url": "https://github.com/branchev/github-user-analyzer",
            "language": "Python"
        }
    ],
    "most_used_language": "Python",
    "technologies": ["Python"],
    "messages": []
}
```

Language analytics are based on the primary language of each repository. Repositories without an identified language are excluded from language calculations.

The most used language is determined by the number of repositories using that language as their primary language.

### GitHub User Repositories

```bash
curl http://localhost:8000/api/v1/users/branchev/repos
```

Returns the complete list of public repositories, including repository metadata provided by the GitHub REST API.

## Error Handling

The application provides centralized exception handling for GitHub API communication errors.

| HTTP Status | Description |
| --- | --- |
| 404 | GitHub user not found. |
| 429 | Local or GitHub API rate limit exceeded. |
| 502 | GitHub API connection failure or unexpected HTTP status. |
| 504 | GitHub API request timeout. |

Rate limit responses include retry information when available.

Users without followers, public repositories, or identifiable repository languages receive informative messages as part of a successful response.

## Rate Limiting

The GitHub REST API allows up to 60 unauthenticated requests per hour, with higher limits available for authenticated requests.

The application implements a configurable rolling window rate limiter using an asynchronous lock and an in-memory deque.

Rate limiting is applied to outgoing GitHub API requests rather than incoming application requests.

A typical user analysis requires two GitHub API requests. Additional requests may be required for repository pagination.

When the local rate limit is exceeded, the application returns HTTP 429 with a `Retry-After` header.

For authenticated usage, the local rate limit can be adjusted according to the applicable GitHub API quota:

```dotenv
GITHUB_API_TOKEN=your_token
GITHUB_RATE_LIMIT=5000
GITHUB_RATE_LIMIT_WINDOW=3600
```

The local rate limiter is process-specific. Its state is reset when the application restarts and is not shared across multiple server workers.

GitHub API rate limits are handled independently of the local rate limiter.

## Project Structure

```text
github-user-analyzer/
├── app/
│   ├── api/
│   │   ├── dependencies.py
│   │   ├── exception_handlers.py
│   │   └── users.py
│   ├── clients/
│   │   └── github.py
│   ├── core/
│   │   ├── config.py
│   │   ├── exceptions.py
│   │   ├── lifespan.py
│   │   └── rate_limiter.py
│   ├── models/
│   │   └── github_user.py
│   ├── schemas/
│   │   └── github_user.py
│   ├── services/
│   │   └── github_user.py
│   └── main.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

The application separates API endpoints, business logic, external API communication, response schemas, and infrastructure concerns.

FastAPI dependency injection and lifespan management provide shared application resources, including the asynchronous HTTP client and rate limiter.

## API Documentation

Interactive API documentation is available at:

- [Swagger UI](http://localhost:8000/docs)
- [ReDoc](http://localhost:8000/redoc)
- [OpenAPI Specification](http://localhost:8000/openapi.json)

## Testing

The backend includes 106 automated unit and integration tests with 100% measured code coverage, including branch coverage.

The test suite covers:

- Domain models and repository analytics.
- Rolling window rate limiting and concurrent requests.
- Application configuration and validation.
- GitHub API communication and pagination.
- Service layer orchestration.
- API endpoints and response serialization.
- Exception handling and HTTP status codes.
- CORS configuration.
- Application lifecycle and resource cleanup.

All tests are isolated from the external GitHub API using mocked HTTP transport and controlled dependencies.

Run all tests:

```bash
python -m pytest
```

Run tests with coverage and enforce a minimum coverage threshold of 90%:

```bash
python -m pytest \
  --cov=app \
  --cov-branch \
  --cov-report=term-missing \
  --cov-report=html \
  --cov-fail-under=90
```

The HTML coverage report is generated in `htmlcov/index.html`.

## References

- [GitHub REST API](https://docs.github.com/en/rest)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [HTTPX Documentation](https://www.python-httpx.org/)
