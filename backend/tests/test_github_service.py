import pytest
from github import BadCredentialsException, RateLimitExceededException

from app.services.github import client as github_client
from app.utils.errors import GitHubAuthError, GitHubRateLimitError


class FakeUser:
    login = "octocat"


class FakeOwner:
    login = "octocat"


class FakeRepo:
    id = 1
    full_name = "octocat/hello-world"
    owner = FakeOwner()
    name = "hello-world"
    private = False
    default_branch = "main"
    description = "desc"
    stargazers_count = 10
    updated_at = None


def test_list_repositories_success(monkeypatch):
    class FakeGithub:
        def __init__(self, *_args, **_kwargs):
            pass

        def get_user(self):
            class U:
                def get_repos(self, sort, direction):
                    return [FakeRepo()]

            return U()

    monkeypatch.setattr(github_client, "Github", FakeGithub)
    repos = github_client.list_repositories("fake-token")
    assert len(repos) == 1
    assert repos[0]["full_name"] == "octocat/hello-world"


def test_list_repositories_bad_credentials(monkeypatch):
    class FakeGithub:
        def __init__(self, *_args, **_kwargs):
            pass

        def get_user(self):
            raise BadCredentialsException(401, {"message": "Bad credentials"}, None)

    monkeypatch.setattr(github_client, "Github", FakeGithub)
    with pytest.raises(GitHubAuthError):
        github_client.list_repositories("bad-token")


def test_list_repositories_rate_limited(monkeypatch):
    class FakeGithub:
        def __init__(self, *_args, **_kwargs):
            pass

        def get_user(self):
            raise RateLimitExceededException(403, {"message": "rate limit"}, None)

    monkeypatch.setattr(github_client, "Github", FakeGithub)
    with pytest.raises(GitHubRateLimitError):
        github_client.list_repositories("token")


@pytest.mark.asyncio
async def test_exchange_code_missing_config(monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("GITHUB_CLIENT_ID", "")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "")
    get_settings.cache_clear()

    from app.utils.errors import GitHubAuthError as Err

    with pytest.raises(Err):
        await github_client.exchange_code_for_token("some-code")
    get_settings.cache_clear()
