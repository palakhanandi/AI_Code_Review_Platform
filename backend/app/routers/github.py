from fastapi import APIRouter, Depends

from app.models.user import User
from app.routers.deps import get_current_user
from app.services.github import client as github_client

router = APIRouter(prefix="/github", tags=["GitHub"])


@router.get("/repos")
def get_repositories(current_user: User = Depends(get_current_user)):
    return github_client.list_repositories(current_user.github_access_token)


@router.get("/repos/{owner}/{repo}/pulls")
def get_pull_requests(owner: str, repo: str, state: str = "open", current_user: User = Depends(get_current_user)):
    return github_client.list_pull_requests(current_user.github_access_token, owner, repo, state)


@router.get("/repos/{owner}/{repo}/pulls/{number}")
def get_pull_request(owner: str, repo: str, number: int, current_user: User = Depends(get_current_user)):
    return github_client.get_pull_request_detail(current_user.github_access_token, owner, repo, number)
