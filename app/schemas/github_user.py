from pydantic import BaseModel, Field


class RepositoryResponse(BaseModel):
    name: str
    html_url: str
    language: str | None = None


class GitHubUserResponse(BaseModel):
    username: str
    followers: int
    repositories: list[RepositoryResponse]
    most_used_language: str | None = None
    technologies: list[str]
    messages: list[str] = Field(default_factory=list)
