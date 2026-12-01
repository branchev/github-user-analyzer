import pytest
from app.models.github_user import GitHubUser


class TestGitHubUser:
    def test_initialization(self) -> None:
        repositories = [{'name': 'repo', 'language': 'Python'}]
        user = GitHubUser(
            username='test-user',
            followers=10,
            repositories=repositories,
        )
        assert user.username == 'test-user'
        assert user.followers == 10
        assert user.repositories == repositories

    @pytest.mark.parametrize(
        ('repositories', 'expected'),
        [
            (
                [
                    {'language': 'Python'},
                    {'language': 'Go'},
                    {'language': 'Python'},
                ],
                'Python',
            ),
            ([{'language': 'Go'}], 'Go'),
            (
                [
                    {'language': None},
                    {'language': 'Python'},
                    {},
                ],
                'Python',
            ),
            (
                [
                    {'language': 'Python'},
                    {'language': 'Go'},
                ],
                'Python',
            ),
            ([{'language': None}, {'language': ''}, {}], None),
            ([], None),
        ],
    )
    def test_get_most_used_language(
        self,
        repositories: list[dict],
        expected: str | None,
    ) -> None:
        user = GitHubUser('test-user', 10, repositories)
        assert user.get_most_used_language() == expected

    @pytest.mark.parametrize(
        ('repositories', 'expected'),
        [
            (
                [
                    {'language': 'Python'},
                    {'language': 'Go'},
                    {'language': 'Python'},
                    {'language': 'HTML'},
                ],
                ['Go', 'HTML', 'Python'],
            ),
            (
                [
                    {'language': None},
                    {'language': 'Python'},
                    {'language': ''},
                    {},
                ],
                ['Python'],
            ),
            ([{'language': None}, {}], []),
            ([], []),
        ],
    )
    def test_get_all_technologies(
        self,
        repositories: list[dict],
        expected: list[str],
    ) -> None:
        user = GitHubUser('test-user', 10, repositories)
        assert user.get_all_technologies() == expected

    @pytest.mark.parametrize(
        ('followers', 'repositories', 'expected'),
        [
            (10, [{'language': 'Python'}], []),
            (
                0,
                [{'language': 'Python'}],
                ['This user has no followers.'],
            ),
            (
                10,
                [],
                ['This user has no public repositories.'],
            ),
            (
                0,
                [],
                [
                    'This user has no followers.',
                    'This user has no public repositories.',
                ],
            ),
            (
                10,
                [{'language': None}],
                ['No repository languages could be identified.'],
            ),
            (
                0,
                [{'language': None}],
                [
                    'This user has no followers.',
                    'No repository languages could be identified.',
                ],
            ),
        ],
    )
    def test_get_messages(
        self,
        followers: int,
        repositories: list[dict],
        expected: list[str],
    ) -> None:
        user = GitHubUser('test-user', followers, repositories)
        assert user.get_messages() == expected
