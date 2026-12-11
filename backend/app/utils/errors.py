"""
Centralized, user-friendly error types. Routers catch the underlying
library exceptions (PyGithub, google-generativeai, DB errors) and re-raise
one of these so the frontend always gets a consistent, safe error shape
(see app/main.py exception handlers).
"""
from fastapi import HTTPException, status


class GitHubAuthError(HTTPException):
    def __init__(self, detail: str = "GitHub authentication failed. Please sign in again."):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


class GitHubAPIError(HTTPException):
    def __init__(self, detail: str = "GitHub API request failed."):
        super().__init__(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail)


class GitHubRateLimitError(HTTPException):
    def __init__(self, detail: str = "GitHub API rate limit exceeded. Please try again later."):
        super().__init__(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=detail)


class RepositoryAccessError(HTTPException):
    def __init__(self, detail: str = "You don't have access to this repository, or it doesn't exist."):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class PullRequestNotFoundError(HTTPException):
    def __init__(self, detail: str = "Pull request not found."):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class EmptyDiffError(HTTPException):
    def __init__(self, detail: str = "This pull request has no analyzable code changes."):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class PullRequestTooLargeError(HTTPException):
    def __init__(self, detail: str = "This pull request is too large to analyze. Try a smaller PR."):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class GeminiAPIError(HTTPException):
    def __init__(self, detail: str = "AI review service is temporarily unavailable."):
        super().__init__(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail)


class GeminiInvalidResponseError(HTTPException):
    def __init__(self, detail: str = "AI review service returned an unexpected response."):
        super().__init__(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail)


class ModelUnavailableError(HTTPException):
    def __init__(self, detail: str = "Bug-prediction model is unavailable."):
        super().__init__(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail)
