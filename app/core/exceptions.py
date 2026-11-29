class GitHubAPIError(Exception):
    """Base exception for GitHub API errors."""


class GitHubUserNotFoundError(GitHubAPIError):
    def __init__(self, username: str) -> None:
        self.username = username
        super().__init__(f'GitHub user {username!r} not found.')


class RateLimitExceededError(Exception):

    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__(
            f'Rate limit exceeded. Retry after {retry_after} seconds.'
        )


class GitHubRateLimitError(GitHubAPIError):
    def __init__(self, retry_after: int | None = None) -> None:
        self.retry_after = retry_after
        super().__init__('GitHub API rate limit exceeded.')


class GitHubConnectionError(GitHubAPIError):
    def __init__(self) -> None:
        super().__init__('Unable to communicate with GitHub API.')


class GitHubTimeoutError(GitHubAPIError):
    def __init__(self) -> None:
        super().__init__('GitHub API request timed out.')


class GitHubResponseError(GitHubAPIError):
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(
            f'GitHub API returned unexpected status {status_code}.')
