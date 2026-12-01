from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.fixture(autouse=True)
def clean_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Isolate tests from local environment variables."""
    variables = [
        'GITHUB_API_BASE_URL',
        'GITHUB_API_TOKEN',
        'GITHUB_API_TIMEOUT',
        'GITHUB_RATE_LIMIT',
        'GITHUB_RATE_LIMIT_WINDOW',
        'CORS_ALLOWED_ORIGINS',
    ]

    for variable in variables:
        monkeypatch.delenv(variable, raising=False)
        monkeypatch.delenv(variable.lower(), raising=False)


class TestSettings:

    def test_default_settings(self) -> None:
        settings = Settings(_env_file=None)
        assert settings.github_api_base_url == 'https://api.github.com'
        assert settings.github_api_token is None
        assert settings.github_api_timeout == 10.0
        assert settings.github_rate_limit == 60
        assert settings.github_rate_limit_window == 3600
        assert settings.cors_allowed_origins == [
            'http://localhost:4200',
        ]

    def test_environment_variables(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setenv(
            'GITHUB_API_BASE_URL',
            'https://github.example.com',
        )
        monkeypatch.setenv('GITHUB_API_TOKEN', 'test-token')
        monkeypatch.setenv('GITHUB_API_TIMEOUT', '20.5')
        monkeypatch.setenv('GITHUB_RATE_LIMIT', '5000')
        monkeypatch.setenv('GITHUB_RATE_LIMIT_WINDOW', '1800')
        monkeypatch.setenv(
            'CORS_ALLOWED_ORIGINS',
            '["http://localhost:3000", "https://example.com"]',
        )

        settings = Settings(_env_file=None)

        assert settings.github_api_base_url == (
            'https://github.example.com'
        )
        assert settings.github_api_token is not None
        assert settings.github_api_token.get_secret_value() == (
            'test-token'
        )
        assert settings.github_api_timeout == 20.5
        assert settings.github_rate_limit == 5000
        assert settings.github_rate_limit_window == 1800
        assert settings.cors_allowed_origins == [
            'http://localhost:3000',
            'https://example.com',
        ]

    def test_empty_environment_variables(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setenv('GITHUB_API_TOKEN', '')
        monkeypatch.setenv('GITHUB_RATE_LIMIT', '')
        monkeypatch.setenv('GITHUB_API_TIMEOUT', '')

        settings = Settings(_env_file=None)

        assert settings.github_api_token is None
        assert settings.github_rate_limit == 60
        assert settings.github_api_timeout == 10.0

    @pytest.mark.parametrize(
        ('field', 'value'),
        [
            ('github_api_timeout', 0),
            ('github_api_timeout', -1),
            ('github_rate_limit', 0),
            ('github_rate_limit', -1),
            ('github_rate_limit_window', 0),
            ('github_rate_limit_window', -1),
        ],
    )
    def test_invalid_configuration(
        self,
        field: str,
        value: int,
    ) -> None:
        with pytest.raises(ValidationError) as exc_info:
            Settings(_env_file=None, **{field: value})

        error = exc_info.value.errors()[0]

        assert error['loc'] == (field,)
        assert error['type'] == 'greater_than'

    def test_load_env_file(self, tmp_path: Path) -> None:
        env_file = tmp_path / '.env'

        env_file.write_text(
            'GITHUB_RATE_LIMIT=5000\n'
            'GITHUB_API_TIMEOUT=15\n'
            'GITHUB_API_TOKEN=test-token\n',
            encoding='utf-8',
        )

        settings = Settings(_env_file=env_file)

        assert settings.github_rate_limit == 5000
        assert settings.github_api_timeout == 15.0
        assert settings.github_api_token is not None
        assert settings.github_api_token.get_secret_value() == (
            'test-token'
        )

    def test_environment_overrides_env_file(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        env_file = tmp_path / '.env'

        env_file.write_text(
            'GITHUB_RATE_LIMIT=100\n',
            encoding='utf-8',
        )

        monkeypatch.setenv('GITHUB_RATE_LIMIT', '5000')
        settings = Settings(_env_file=env_file)
        assert settings.github_rate_limit == 5000

    def test_token_is_masked(self) -> None:
        settings = Settings(
            _env_file=None,
            github_api_token='test-secret-token',
        )

        assert settings.github_api_token is not None
        assert 'test-secret-token' not in repr(settings)
        assert str(settings.github_api_token) == '**********'

    def test_cors_origins_are_independent(self) -> None:
        first = Settings(_env_file=None)
        second = Settings(_env_file=None)

        first.cors_allowed_origins.append('https://example.com')
        assert second.cors_allowed_origins == [
            'http://localhost:4200',
        ]
