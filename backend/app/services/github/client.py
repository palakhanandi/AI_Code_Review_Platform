
"""
GitHub integration service.

Handles:
- GitHub OAuth authorization URL generation
- OAuth code exchange for access token
- GitHub user profile retrieval
- Repository, branch, pull request, and diff retrieval
- Consistent error handling
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

import httpx

from github import (
    Github,
    GithubException,
    RateLimitExceededException,
    BadCredentialsException,
)

from app.config import get_settings
from app.utils.errors import GitHubAuthError, GitHubAPIError


settings = get_settings()

GITHUB_API_BASE_URL = "https://api.github.com"

GITHUB_OAUTH_AUTHORIZE_URL = (
    "https://github.com/login/oauth/authorize"
)

GITHUB_OAUTH_TOKEN_URL = (
    "https://github.com/login/oauth/access_token"
)

GITHUB_HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


# ---------------------------------------------------------
# OAuth: Generate authorization URL
# ---------------------------------------------------------

def build_authorize_url(state: str) -> str:
    """Build the GitHub OAuth authorization URL."""

    if not settings.GITHUB_CLIENT_ID:
        raise GitHubAuthError(
            "GitHub Client ID is not configured."
        )

    if not settings.GITHUB_REDIRECT_URI:
        raise GitHubAuthError(
            "GitHub redirect URI is not configured."
        )

    params = {
        "client_id": settings.GITHUB_CLIENT_ID,
        "redirect_uri": settings.GITHUB_REDIRECT_URI,
        "scope": settings.GITHUB_OAUTH_SCOPE,
        "state": state,
        "allow_signup": "true",
    }

    return (
        f"{GITHUB_OAUTH_AUTHORIZE_URL}?"
        f"{urlencode(params)}"
    )


# ---------------------------------------------------------
# OAuth: Exchange authorization code for access token
# ---------------------------------------------------------

async def exchange_code_for_token(code: str) -> str:
    """
    Exchange GitHub OAuth authorization code for access token.

    Displays GitHub's actual error response when token
    exchange fails, instead of hiding it behind HTTP 400.
    """

    if not settings.GITHUB_CLIENT_ID:
        raise GitHubAuthError(
            "GitHub Client ID is not configured."
        )

    if not settings.GITHUB_CLIENT_SECRET:
        raise GitHubAuthError(
            "GitHub Client Secret is not configured."
        )

    if not code:
        raise GitHubAuthError(
            "GitHub authorization code is missing."
        )

    payload = {
        "client_id": settings.GITHUB_CLIENT_ID,
        "client_secret": settings.GITHUB_CLIENT_SECRET,
        "code": code,
        "redirect_uri": settings.GITHUB_REDIRECT_URI,
    }

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/x-www-form-urlencoded",
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                GITHUB_OAUTH_TOKEN_URL,
                data=payload,
                headers=headers,
            )

        # Debug information: does not print your secret.
        print(
            "GitHub OAuth status:",
            response.status_code,
        )

        print(
            "GitHub OAuth response:",
            response.text,
        )

        try:
            data = response.json()
        except ValueError as exc:
            raise GitHubAuthError(
                "GitHub returned an invalid OAuth response."
            ) from exc

        access_token = data.get("access_token")

        if response.status_code != 200 or not access_token:

            error = data.get(
                "error",
                "unknown_error",
            )

            description = data.get(
                "error_description",
                "GitHub did not return an access token.",
            )

            raise GitHubAuthError(
                f"GitHub OAuth error: {error} - {description}"
            )

        return access_token

    except httpx.RequestError as exc:
        raise GitHubAuthError(
            f"Unable to connect to GitHub: {exc}"
        ) from exc


# ---------------------------------------------------------
# GitHub API: Fetch user profile
# ---------------------------------------------------------

async def fetch_github_profile(
    access_token: str,
) -> dict[str, Any]:
    """Fetch authenticated GitHub user profile."""

    if not access_token:
        raise GitHubAuthError(
            "GitHub access token is missing."
        )

    headers = {
        **GITHUB_HEADERS,
        "Authorization": f"Bearer {access_token}",
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                f"{GITHUB_API_BASE_URL}/user",
                headers=headers,
            )

            response.raise_for_status()

            return response.json()

    except httpx.HTTPStatusError as exc:
        raise GitHubAuthError(
            "Unable to fetch GitHub profile: "
            f"HTTP {exc.response.status_code}"
        ) from exc

    except httpx.RequestError as exc:
        raise GitHubAPIError(
            f"GitHub connection failed: {exc}"
        ) from exc


# ---------------------------------------------------------
# GitHub API: Create authenticated GitHub client
# ---------------------------------------------------------

def get_github_client(access_token: str) -> Github:
    """Create a PyGithub client using an access token."""

    if not access_token:
        raise GitHubAuthError(
            "GitHub access token is missing."
        )

    return Github(access_token)


# ---------------------------------------------------------
# GitHub API: Error handling helper
# ---------------------------------------------------------

def handle_github_exception(
    exc: GithubException,
) -> None:
    """Translate PyGithub exceptions into application errors."""

    if isinstance(exc, BadCredentialsException):
        raise GitHubAuthError(
            "GitHub authentication failed. "
            "Please reconnect your account."
        ) from exc

    if isinstance(exc, RateLimitExceededException):
        raise GitHubAPIError(
            "GitHub API rate limit exceeded. "
            "Please try again later."
        ) from exc

    if exc.status == 404:
        raise GitHubAPIError(
            "The requested GitHub resource was not found "
            "or is not accessible."
        ) from exc

    if exc.status == 403:
        raise GitHubAPIError(
            "GitHub access denied. "
            "Check repository permissions."
        ) from exc

    raise GitHubAPIError(
        f"GitHub API error: {exc.data}"
    ) from exc


# ---------------------------------------------------------
# GitHub API: Get repositories
# ---------------------------------------------------------

def get_user_repositories(
    access_token: str,
) -> list[dict[str, Any]]:
    """Get repositories accessible to the authenticated user."""

    github = get_github_client(access_token)

    try:
        repositories = github.get_user().get_repos()

        return [
            {
                "id": repo.id,
                "name": repo.name,
                "full_name": repo.full_name,
                "description": repo.description,
                "private": repo.private,
                "html_url": repo.html_url,
                "default_branch": repo.default_branch,
                "language": repo.language,
                "updated_at": (
                    repo.updated_at.isoformat()
                    if repo.updated_at
                    else None
                ),
            }
            for repo in repositories
        ]

    except GithubException as exc:
        handle_github_exception(exc)


# ---------------------------------------------------------
# GitHub API: Get branches
# ---------------------------------------------------------

def get_repository_branches(
    access_token: str,
    owner: str,
    repo_name: str,
) -> list[dict[str, Any]]:
    """Get branches of a repository."""

    github = get_github_client(access_token)

    try:
        repository = github.get_repo(
            f"{owner}/{repo_name}"
        )

        return [
            {
                "name": branch.name,
                "commit_sha": branch.commit.sha,
                "protected": branch.protected,
            }
            for branch in repository.get_branches()
        ]

    except GithubException as exc:
        handle_github_exception(exc)


# ---------------------------------------------------------
# GitHub API: Get pull requests
# ---------------------------------------------------------

def get_repository_pull_requests(
    access_token: str,
    owner: str,
    repo_name: str,
    state: str = "open",
) -> list[dict[str, Any]]:
    """Get pull requests from a repository."""

    github = get_github_client(access_token)

    try:
        repository = github.get_repo(
            f"{owner}/{repo_name}"
        )

        pull_requests = repository.get_pulls(
            state=state
        )

        return [
            {
                "number": pr.number,
                "title": pr.title,
                "body": pr.body,
                "state": pr.state,
                "html_url": pr.html_url,
                "user": (
                    pr.user.login
                    if pr.user
                    else None
                ),
                "base_branch": pr.base.ref,
                "head_branch": pr.head.ref,
                "created_at": (
                    pr.created_at.isoformat()
                    if pr.created_at
                    else None
                ),
                "updated_at": (
                    pr.updated_at.isoformat()
                    if pr.updated_at
                    else None
                ),
            }
            for pr in pull_requests
        ]

    except GithubException as exc:
        handle_github_exception(exc)


# ---------------------------------------------------------
# GitHub API: Get pull request changed files / diff
# ---------------------------------------------------------

def get_pull_request_files(
    access_token: str,
    owner: str,
    repo_name: str,
    pull_number: int,
) -> list[dict[str, Any]]:
    """Get files changed in a pull request."""

    github = get_github_client(access_token)

    try:
        repository = github.get_repo(
            f"{owner}/{repo_name}"
        )

        pull_request = repository.get_pull(
            pull_number
        )

        return [
            {
                "filename": file.filename,
                "status": file.status,
                "additions": file.additions,
                "deletions": file.deletions,
                "changes": file.changes,
                "patch": file.patch,
                "raw_url": file.raw_url,
            }
            for file in pull_request.get_files()
        ]

    except GithubException as exc:
        handle_github_exception(exc)

# ---------------------------------------------------------
# Backward-compatible function names used by github router
# ---------------------------------------------------------



# ---------------------------------------------------------
# Backward-compatible functions used by GitHub router
# ---------------------------------------------------------

def list_repositories(
    access_token: str,
) -> list[dict[str, Any]]:
    return get_user_repositories(access_token)


def list_pull_requests(
    access_token: str,
    owner: str,
    repo: str,
    state: str = "open",
) -> list[dict[str, Any]]:
    return get_repository_pull_requests(
        access_token,
        owner,
        repo,
        state,
    )



def get_pull_request_detail(
    access_token: str,
    owner: str,
    repo: str,
    number: int,
) -> dict[str, Any]:
    """
    Get detailed information about a pull request,
    including all changed files and their code patches.
    """

    github = get_github_client(access_token)

    try:
        repository = github.get_repo(f"{owner}/{repo}")
        pr = repository.get_pull(number)

        # Fetch changed files from GitHub
        files = get_pull_request_files(
            access_token=access_token,
            owner=owner,
            repo_name=repo,
            pull_number=number,
        )

        return {
            "number": pr.number,
            "title": pr.title,
            "body": pr.body,
            "description": pr.body,
            "state": pr.state,
            "html_url": pr.html_url,

            # Author information
            "user": pr.user.login if pr.user else None,
            "author": pr.user.login if pr.user else None,

            # Branch information
            "base_branch": pr.base.ref,
            "head_branch": pr.head.ref,

            # Dates
            "created_at": (
                pr.created_at.isoformat()
                if pr.created_at else None
            ),
            "updated_at": (
                pr.updated_at.isoformat()
                if pr.updated_at else None
            ),

            # Pull request status
            "merged": pr.merged,
            "mergeable": pr.mergeable,

            # Change statistics
            "additions": pr.additions,
            "deletions": pr.deletions,
            "changed_files": pr.changed_files,
            "commits": pr.commits,

            # IMPORTANT: Required by review.py
            "files": files,
        }

    except GithubException as exc:
        handle_github_exception(exc)
