class GitHubAPIError(Exception):
    """Base exception for github API errors."""


class GitHubUserNotFoundError(GitHubAPIError):
    
    def __init__(self, username: str) -> None:
        self.username = username
        super().__init__(f'GitHub user {username!r} not found.')

class RateLimitExceededError(Exception):
    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__(
            f'rate limit exceeded. Retry after {retry_after} seconds'
        )
