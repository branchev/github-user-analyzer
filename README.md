
# GitHub User Analyzer

A REST API built with FastAPI for analyzing GitHub users,
repositories, and programming language usage.

## Tech Stack

- Python
- FastAPI
- Uvicorn
- HTTPX
- Pydantic
- Pydantic Settings
- Pytest

## Getting Started

### Prerequisites

- Python 3.10+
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
python3 -m venv .venv
source .venv/bin/activate
```

Install the project dependencies:

```bash
pip install -r requirements.txt
```

### Configuration

Application settings are managed using Pydantic Settings and can be
configured through environment variables or a local `.env` file.

Create a local configuration file:

```bash
cp .env.example .env
```

The following environment variables are available:

| Variable | Default | Description |
| --- | --- | --- |
| `GITHUB_API_BASE_URL` | `https://api.github.com` | GitHub REST API base URL. |
| `GITHUB_API_TOKEN` | Empty | Optional GitHub personal access token. |
| `GITHUB_API_TIMEOUT` | `10` | HTTP request timeout in seconds. |
| `GITHUB_RATE_LIMIT` | `60` | Maximum number of outgoing requests per rate limit window. |
| `GITHUB_RATE_LIMIT_WINDOW` | `3600` | Rate limit window duration in seconds. |

All settings have default values, allowing the application to start
without a `.env` file.

The `.env` file is excluded from version control to prevent accidental
exposure of sensitive credentials.

**Implementation status:** These settings are currently defined and
validated. Their integration with the GitHub API client, authentication,
and application-level rate limiter is pending.

### Running the Application

Start the development server:

```bash
uvicorn app.main:app --reload
```

The application will be available at:

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### API Documentation

Once the server is running, the interactive API documentation
is available at:

- [Swagger UI](http://localhost:8000/docs)
- [ReDoc](http://localhost:8000/redoc)
- [OpenAPI Specification](http://localhost:8000/openapi.json)

Swagger UI allows you to explore and test the available API
endpoints directly from your browser.

### Health Check

Verify that the application is running:

```bash
curl http://localhost:8000/health
```

Expected response (HTTP 200):

```json
{
    "status": "ok"
}
```
с