from pydantic import BaseModel


class RepositoryOut(BaseModel):
    id: int
    full_name: str
    owner: str
    name: str
    private: bool
    default_branch: str
    description: str | None = None
    stargazers_count: int | None = 0
    updated_at: str | None = None


class PullRequestOut(BaseModel):
    number: int
    title: str
    author: str | None = None
    state: str
    base_branch: str
    head_branch: str
    created_at: str | None = None
    changed_files: int | None = None
    additions: int | None = None
    deletions: int | None = None
    html_url: str | None = None


class PullRequestFileOut(BaseModel):
    filename: str
    status: str  # added|removed|modified|renamed
    additions: int
    deletions: int
    changes: int
    patch: str | None = None  # unified diff text, may be None for binary/huge files


class PullRequestDetailOut(BaseModel):
    number: int
    title: str
    description: str | None = None
    author: str | None = None
    base_branch: str
    head_branch: str
    state: str
    files: list[PullRequestFileOut]
