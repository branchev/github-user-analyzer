
# GitHub User Analyzer

A REST API built with FastAPI for analyzing GitHub users,
repositories, and programming language usage.

## Tech Stack

- Python
- FastAPI
- Uvicorn
- HTTPX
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