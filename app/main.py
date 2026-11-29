from fastapi import FastAPI

app = FastAPI(
    title='GitHub User Analyzer',
    description='REST API for GitHub user and repository analytics.',
    version='0.1.0',
)


@app.get('/health', tags=['Health'])
async def health_check() -> dict[str, str]:
    return {'status': 'ok'}