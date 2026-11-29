from collections import Counter


class GitHubUser:
    """Represent a GitHub user and provide repository analytics."""

    def __init__(
        self,
        username: str,
        followers: int,
        repositories: list[dict],
    ) -> None:
        self.username = username
        self.followers = followers
        self.repositories = repositories

    def get_most_used_language(self) -> str | None:
        languages = [
            repo['language']
            for repo in self.repositories
            if repo.get('language')
        ]
        if not languages:
            return None

        language_counts = Counter(languages)
        return max(language_counts, key=language_counts.get)

    def get_all_technologies(self) -> list[str]:
        return sorted({
            repo['language']
            for repo in self.repositories
            if repo.get('language')
        })

    def get_messages(self) -> list[str]:
        messages = []

        if not self.followers:
            messages.append('This user has no followers.')

        if not self.repositories:
            messages.append('This user has no public repositories.')
        elif not self.get_all_technologies():
            messages.append('No repository languages could be identified.')
        return messages
