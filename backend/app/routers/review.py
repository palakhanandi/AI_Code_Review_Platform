
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.models.review_issue import ReviewIssue
from app.models.review_report import ReviewReport
from app.models.review_session import ReviewSession
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.review import (
    ReviewRequest,
    ReviewSessionOut,
    ReviewHistoryItemOut,
    CodeBertResultOut,
    IssueOut,
)
from app.services.gemini.review_service import run_gemini_review
from app.services.github import client as github_client
from app.services.ml.inference import predict_files
from app.services.review.aggregator import aggregate
from app.services.review.report_generator import generate_review_pdf
from app.utils.errors import (
    EmptyDiffError,
    GeminiAPIError,
    GeminiInvalidResponseError,
    PullRequestTooLargeError,
)

router = APIRouter(tags=["Review"])
settings = get_settings()


# =========================================================
# REPOSITORY HELPERS
# =========================================================

def _get_or_create_repository(
    db: Session,
    user: User,
    owner: str,
    repo: str,
) -> Repository:

    full_name = f"{owner}/{repo}"

    repository = (
        db.query(Repository)
        .filter(
            Repository.full_name == full_name,
            Repository.user_id == user.id,
        )
        .first()
    )

    if repository:
        return repository

    repository = Repository(
        user_id=user.id,
        github_repo_id=0,
        owner=owner,
        name=repo,
        full_name=full_name,
    )

    db.add(repository)
    db.commit()
    db.refresh(repository)

    return repository


def _get_or_create_pull_request(
    db: Session,
    repository: Repository,
    pr_data: dict,
) -> PullRequest:

    pr = (
        db.query(PullRequest)
        .filter(
            PullRequest.repository_id == repository.id,
            PullRequest.github_pr_number == pr_data["number"],
        )
        .first()
    )

    if pr:
        pr.title = pr_data["title"]
        pr.description = pr_data.get("description")
        pr.author = pr_data.get("author")
        pr.base_branch = pr_data.get("base_branch")
        pr.head_branch = pr_data.get("head_branch")
        pr.state = pr_data.get("state", "open")

    else:
        pr = PullRequest(
            repository_id=repository.id,
            github_pr_number=pr_data["number"],
            title=pr_data["title"],
            description=pr_data.get("description"),
            author=pr_data.get("author"),
            base_branch=pr_data.get("base_branch"),
            head_branch=pr_data.get("head_branch"),
            state=pr_data.get("state", "open"),
        )

        db.add(pr)

    db.commit()
    db.refresh(pr)

    return pr


def _get_or_create_upload_records(
    db: Session,
    user: User,
):
    """Get or create the placeholder repository and pull request."""

    repository = (
        db.query(Repository)
        .filter(
            Repository.user_id == user.id,
            Repository.full_name == "Uploaded Code/Local Files",
        )
        .first()
    )

    if not repository:
        repository = Repository(
            user_id=user.id,
            github_repo_id=0,
            owner="Uploaded Code",
            name="Local Files",
            full_name="Uploaded Code/Local Files",
        )

        db.add(repository)
        db.flush()

    pr_record = (
        db.query(PullRequest)
        .filter(
            PullRequest.repository_id == repository.id,
            PullRequest.github_pr_number == 0,
        )
        .first()
    )

    if not pr_record:
        pr_record = PullRequest(
            repository_id=repository.id,
            github_pr_number=0,
            title="Uploaded Code Review",
            description="Review created from uploaded source-code files.",
            author="Local Upload",
            base_branch="local",
            head_branch="uploaded-files",
            state="uploaded",
        )

        db.add(pr_record)
        db.flush()

    return repository, pr_record


# =========================================================
# REVIEW RESPONSE HELPERS
# =========================================================

def _session_to_out(
    session: ReviewSession,
    repo_full_name: str,
    pr_number: int,
    pr_title: str,
) -> ReviewSessionOut:

    return ReviewSessionOut(
        id=session.id,
        status=session.status,
        error_message=session.error_message,
        repository_full_name=repo_full_name,
        pr_number=pr_number,
        pr_title=pr_title,
        files_analyzed=session.files_analyzed,
        lines_changed=session.lines_changed,
        codebert=CodeBertResultOut(
            vulnerable_probability=session.codebert_vulnerable_probability,
            predicted_label=session.codebert_predicted_label,
            model_source=session.codebert_model_source,
            per_file=session.codebert_per_file,
        ),
        gemini_summary=session.gemini_summary,
        gemini_overall_score=session.gemini_overall_score,
        gemini_report=session.gemini_raw_response,
        issues=[
            IssueOut.model_validate(issue)
            for issue in session.issues
        ],
        created_at=session.created_at,
        completed_at=session.completed_at,
    )


def _issue_to_dict(issue) -> dict:

    return {
        "source": getattr(issue, "source", "gemini"),
        "category": getattr(issue, "category", "Code Quality"),
        "severity": getattr(issue, "severity", "Info"),
        "title": getattr(issue, "title", "Review issue"),
        "file_path": getattr(issue, "file_path", None),
        "line_number": getattr(issue, "line_number", None),
        "description": getattr(issue, "description", ""),
        "suggestion": getattr(issue, "suggestion", ""),
    }


# =========================================================
# GITHUB PULL REQUEST REVIEW
# =========================================================

@router.post("/review", response_model=ReviewSessionOut)
def run_review(
    payload: ReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run the hybrid CodeBERT and Gemini review for a GitHub PR."""

    token = current_user.github_access_token

    if not token:
        raise HTTPException(
            status_code=401,
            detail="GitHub account is not connected.",
        )

    pr_detail = github_client.get_pull_request_detail(
        token,
        payload.owner,
        payload.repo,
        payload.pr_number,
    )

    files = pr_detail["files"]

    if not files:
        raise EmptyDiffError()

    if len(files) > settings.MAX_FILES_PER_REVIEW:
        raise PullRequestTooLargeError(
            f"This PR changes {len(files)} files, which exceeds "
            f"the configured limit of {settings.MAX_FILES_PER_REVIEW}."
        )

    total_chars = 0
    trimmed_files = []

    for file_data in files:

        patch = (
            file_data.get("patch") or ""
        )[:settings.MAX_DIFF_CHARS_PER_FILE]

        total_chars += len(patch)

        if total_chars > settings.MAX_TOTAL_DIFF_CHARS:
            break

        trimmed_files.append({
            **file_data,
            "patch": patch,
        })

    if not trimmed_files:
        raise EmptyDiffError()

    repository = _get_or_create_repository(
        db,
        current_user,
        payload.owner,
        payload.repo,
    )

    pr_record = _get_or_create_pull_request(
        db,
        repository,
        pr_detail,
    )

    session = ReviewSession(
        user_id=current_user.id,
        pull_request_id=pr_record.id,
        status="running",
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    try:

        # CODEBERT ANALYSIS

        predictions, model_source = predict_files(trimmed_files)

        if predictions:

            max_prediction = max(
                predictions,
                key=lambda item: item.vulnerable_probability,
            )

            session.codebert_vulnerable_probability = (
                max_prediction.vulnerable_probability
            )

            session.codebert_predicted_label = (
                max_prediction.predicted_label
            )

        else:
            session.codebert_vulnerable_probability = None
            session.codebert_predicted_label = None

        session.codebert_model_source = model_source

        session.codebert_per_file = [
            {
                "filename": prediction.filename,
                "probability": prediction.vulnerable_probability,
                "label": prediction.predicted_label,
            }
            for prediction in predictions
        ]

        # GEMINI ANALYSIS

        gemini_result = None

        try:
            gemini_result = run_gemini_review(
                pr_detail["title"],
                pr_detail.get("description") or "",
                trimmed_files,
            )

            session.gemini_summary = gemini_result["summary"]
            session.gemini_overall_score = gemini_result["overall_score"]
            session.gemini_raw_response = gemini_result

        except (GeminiAPIError, GeminiInvalidResponseError) as exc:

            session.gemini_summary = (
                f"AI review unavailable: {exc.detail}"
            )

            session.gemini_overall_score = None
            session.gemini_raw_response = None

        # AGGREGATE ISSUES

        aggregated_issues, _stats = aggregate(
            predictions,
            model_source,
            gemini_result,
        )

        for issue in aggregated_issues:
            db.add(
                ReviewIssue(
                    review_session_id=session.id,
                    source=issue.source,
                    category=issue.category,
                    severity=issue.severity,
                    title=issue.title,
                    file_path=issue.file_path,
                    line_number=issue.line_number,
                    description=issue.description,
                    suggestion=issue.suggestion,
                )
            )

        session.files_analyzed = len(trimmed_files)

        session.lines_changed = sum(
            file_data.get("additions", 0)
            + file_data.get("deletions", 0)
            for file_data in files
        )

        session.status = "completed"
        session.completed_at = datetime.utcnow()

        db.commit()
        db.refresh(session)

    except Exception as exc:

        db.rollback()

        # Record the failure in the existing review session.
        failed_session = (
            db.query(ReviewSession)
            .filter(ReviewSession.id == session.id)
            .first()
        )

        if failed_session:
            failed_session.status = "failed"
            failed_session.error_message = str(exc)[:2000]
            failed_session.completed_at = datetime.utcnow()
            db.commit()

        raise

    return _session_to_out(
        session,
        repository.full_name,
        pr_record.github_pr_number,
        pr_record.title,
    )


# =========================================================
# UPLOAD CODE REVIEW - SAVE IN SQLITE
# =========================================================

@router.post("/review/upload")
async def review_uploaded_code(
    files: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Review uploaded source-code files using CodeBERT and Gemini.

    CodeBERT: Vulnerability analysis on Python files.
    Gemini: Code review on all supported uploaded files.
    Database: Saves review sessions and issues in existing tables.
    """

    allowed_extensions = {
        ".py",
        ".java",
        ".cpp",
        ".c",
        ".js",
        ".jsx",
        ".ts",
        ".tsx",
        ".html",
        ".css",
        ".php",
        ".sql",
    }

    max_file_size = 1024 * 1024
    max_files = settings.MAX_FILES_PER_REVIEW

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload at least one source-code file.",
        )

    if len(files) > max_files:
        raise HTTPException(
            status_code=400,
            detail=f"You can upload a maximum of {max_files} files.",
        )

    review_files = []
    python_files = []
    total_chars = 0

    # READ AND VALIDATE FILES

    try:

        for uploaded_file in files:

            filename = uploaded_file.filename or "unknown"
            extension = Path(filename).suffix.lower()

            if extension not in allowed_extensions:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported file type: {filename}",
                )

            content = await uploaded_file.read(max_file_size + 1)

            if len(content) > max_file_size:
                raise HTTPException(
                    status_code=400,
                    detail=f"{filename} exceeds the 1 MB file limit.",
                )

            try:
                source_code = content.decode("utf-8-sig")

            except UnicodeDecodeError as exc:
                raise HTTPException(
                    status_code=400,
                    detail=f"{filename} is not a valid UTF-8 text file.",
                ) from exc

            if not source_code.strip():
                continue

            remaining = settings.MAX_TOTAL_DIFF_CHARS - total_chars

            if remaining <= 0:
                break

            # Keep complete uploaded lines within both review prompt limits.
            # The source field is the authoritative evidence map; the patch
            # field remains for the existing CodeBERT diff interface.
            source_code = source_code[:min(remaining, settings.MAX_DIFF_CHARS_PER_FILE // 2)]
            total_chars += len(source_code)

            patch = "\n".join(
                "+" + line
                for line in source_code.splitlines()
            )

            review_file = {
                "filename": filename,
                "status": "added",
                "additions": len(source_code.splitlines()),
                "deletions": 0,
                "patch": patch[:settings.MAX_DIFF_CHARS_PER_FILE],
                "source": source_code,
            }

            review_files.append(review_file)

            if extension == ".py":
                python_files.append(review_file)

    finally:
        for uploaded_file in files:
            await uploaded_file.close()

    if not review_files:
        raise HTTPException(
            status_code=400,
            detail="No readable source-code content was found.",
        )

    # RUN CODEBERT AND GEMINI

    try:

        if python_files:

            predictions, model_source = predict_files(python_files)

            if predictions:

                max_prediction = max(
                    predictions,
                    key=lambda item: item.vulnerable_probability,
                )

                vulnerable_probability = (
                    max_prediction.vulnerable_probability
                )

                predicted_label = max_prediction.predicted_label

            else:
                vulnerable_probability = None
                predicted_label = None

        else:
            predictions = []
            model_source = "not_applicable"
            vulnerable_probability = None
            predicted_label = None

        gemini_result = run_gemini_review(
            "Uploaded Code Review",
            "The user uploaded source-code files for analysis.",
            review_files,
        )

        aggregated_issues, _stats = aggregate(
            predictions,
            model_source,
            gemini_result,
        )

    except (GeminiAPIError, GeminiInvalidResponseError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini review failed: {exc.detail}",
        ) from exc

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Code review failed: {str(exc)}",
        ) from exc

    # SAVE REVIEW IN EXISTING SQLITE TABLES

    try:

        repository, pr_record = _get_or_create_upload_records(
            db,
            current_user,
        )

        session = ReviewSession(
            user_id=current_user.id,
            pull_request_id=pr_record.id,
            status="completed",

            codebert_vulnerable_probability=vulnerable_probability,
            codebert_predicted_label=predicted_label,
            codebert_model_source=model_source,

            codebert_per_file=[
                {
                    "filename": prediction.filename,
                    "probability": prediction.vulnerable_probability,
                    "label": prediction.predicted_label,
                }
                for prediction in predictions
            ],

            gemini_summary=gemini_result["summary"],
            gemini_overall_score=gemini_result["overall_score"],
            gemini_raw_response=gemini_result,

            files_analyzed=len(review_files),

            lines_changed=sum(
                file_data.get("additions", 0)
                + file_data.get("deletions", 0)
                for file_data in review_files
            ),

            created_at=datetime.utcnow(),
            completed_at=datetime.utcnow(),
        )

        db.add(session)
        db.flush()

        for issue in aggregated_issues:

            db.add(
                ReviewIssue(
                    review_session_id=session.id,
                    source=getattr(issue, "source", "gemini"),
                    category=getattr(issue, "category", "Code Quality"),
                    severity=getattr(issue, "severity", "Info"),
                    title=getattr(issue, "title", "Review issue"),
                    file_path=getattr(issue, "file_path", None),
                    line_number=getattr(issue, "line_number", None),
                    description=getattr(issue, "description", ""),
                    suggestion=getattr(issue, "suggestion", ""),
                )
            )

        db.commit()
        db.refresh(session)

    except Exception as exc:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to save uploaded review: {str(exc)}",
        ) from exc

    # RETURN RESPONSE

    return {
        "review_session_id": session.id,
        "status": "completed",
        "files_analyzed": len(review_files),

        "codebert": {
            "model_source": model_source,
            "analyzed": bool(python_files),
            "files_analyzed": len(python_files),
            "vulnerable_probability": vulnerable_probability,
            "predicted_label": predicted_label,

            "per_file": [
                {
                    "filename": prediction.filename,
                    "probability": prediction.vulnerable_probability,
                    "label": prediction.predicted_label,
                }
                for prediction in predictions
            ],
        },

        "gemini_summary": gemini_result["summary"],
        "gemini_overall_score": gemini_result["overall_score"],

        "issues": [
            _issue_to_dict(issue)
            for issue in aggregated_issues
        ],

        "recommendations": gemini_result.get("recommendations", []),
    }


# =========================================================
# GET REVIEW DETAILS
# =========================================================

@router.get(
    "/review/{session_id}",
    response_model=ReviewSessionOut,
)
def get_review(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    session = (
        db.query(ReviewSession)
        .filter(
            ReviewSession.id == session_id,
            ReviewSession.user_id == current_user.id,
        )
        .first()
    )

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Review session not found.",
        )

    pr = session.pull_request

    return _session_to_out(
        session,
        pr.repository.full_name,
        pr.github_pr_number,
        pr.title,
    )


# =========================================================
# DOWNLOAD PDF REPORT
# =========================================================

@router.get("/review/{session_id}/report")
def download_report(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    session = (
        db.query(ReviewSession)
        .filter(
            ReviewSession.id == session_id,
            ReviewSession.user_id == current_user.id,
        )
        .first()
    )

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Review session not found.",
        )

    pr = session.pull_request

    existing = (
        db.query(ReviewReport)
        .filter(
            ReviewReport.review_session_id == session.id
        )
        .first()
    )

    # Rebuild from the current detailed template so previously cached reports
    # also include evidence and the complete explanations.
    file_path = generate_review_pdf(
        session,
        session.issues,
        pr.repository.full_name,
        pr.title,
        pr.github_pr_number,
    )

    if existing:
        existing.file_path = file_path
        existing.summary_text = session.gemini_summary
    else:
        report = ReviewReport(
            review_session_id=session.id,
            file_path=file_path,
            summary_text=session.gemini_summary,
        )
        db.add(report)

    db.commit()

    return FileResponse(
        file_path,
        filename="review_report.pdf",
        media_type="application/pdf",
    )


# =========================================================
# REVIEW HISTORY
# =========================================================

@router.get(
    "/history",
    response_model=list[ReviewHistoryItemOut],
)
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    sessions = (
        db.query(ReviewSession)
        .filter(ReviewSession.user_id == current_user.id)
        .order_by(ReviewSession.created_at.desc())
        .limit(100)
        .all()
    )

    results = []

    for session in sessions:

        pr = session.pull_request

        results.append(
            ReviewHistoryItemOut(
                id=session.id,
                repository_full_name=pr.repository.full_name,
                pr_number=pr.github_pr_number,
                pr_title=pr.title,
                status=session.status,
                overall_score=session.gemini_overall_score,
                vulnerable_probability=(
                    session.codebert_vulnerable_probability
                ),
                created_at=session.created_at,
            )
        )

    return results


