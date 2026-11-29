class GitHubAPIError(Exception):
    """Base exception for github API errors."""


class GitHubUserNotFoundError(GitHubAPIError):
    
    def __init__(self, username: str) -> None:
        self.username = username
        super().__init__(f'GitHub user {username!r} not found.')
