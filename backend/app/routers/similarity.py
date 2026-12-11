
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field


router = APIRouter(
    prefix="/similarity",
    tags=["Code Similarity"],
)


class SimilarityRequest(BaseModel):

    code_a: str = Field(
        min_length=1,
        max_length=100000,
    )

    code_b: str = Field(
        min_length=1,
        max_length=100000,
    )


@router.post("/compare")
def compare_code(request: SimilarityRequest):
    """
    Compare two Python code snippets using Siamese CodeBERT.

    The similarity inference module is imported only when
    this endpoint is requested.
    """

    try:

        # Lazy import: prevents Transformers from loading
        # during FastAPI application startup.
        from app.models.reviewforge_python_code_similarity.inference import (
            predict_similarity,
        )

        result = predict_similarity(
            code_a=request.code_a,
            code_b=request.code_b,
            require_valid_python=True,
        )

        return {
            "success": True,
            "classification": result["classification"],
            "classification_probability": (
                result["classification_probability"]
            ),
            "cosine_similarity": (
                result["cosine_similarity"]
            ),
            "threshold": result["threshold"],
            "threshold_applies_to": (
                result["threshold_applies_to"]
            ),
            "code_a_info": result["a"],
            "code_b_info": result["b"],
            "model_version": result["model_version"],
            "disclaimer": result["disclaimer"],
        }

    except ValueError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                "Code similarity prediction failed: "
                f"{str(exc)}"
            ),
        ) from exc
