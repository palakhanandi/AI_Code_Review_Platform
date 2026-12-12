
import json
import logging
import os
from functools import lru_cache

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from gradio_client import Client

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/similarity",
    tags=["Code Similarity"],
)


class SimilarityRequest(BaseModel):
    code_a: str = Field(min_length=1, max_length=100000)
    code_b: str = Field(min_length=1, max_length=100000)


@lru_cache(maxsize=1)
def get_similarity_client():
    space_url = os.getenv("HF_SIMILARITY_API_URL")
    hf_token = os.getenv("HF_TOKEN")

    if not space_url:
        raise RuntimeError("HF_SIMILARITY_API_URL is not configured")

    if not hf_token:
        raise RuntimeError("HF_TOKEN is not configured")

    return Client(
        space_url,
        hf_token=hf_token,
    )


def normalize_result(result):
    if isinstance(result, list) and len(result) == 1:
        result = result[0]

    if isinstance(result, str):
        try:
            result = json.loads(result)
        except json.JSONDecodeError:
            return {"result": result}

    if isinstance(result, dict):
        # Some Gradio outputs wrap the actual JSON result.
        if "data" in result and isinstance(result["data"], dict):
            result = result["data"]

        return result

    return {"result": result}


@router.post("/compare")
def compare_code(request: SimilarityRequest):
    try:
        client = get_similarity_client()

        result = client.predict(
            code_a=request.code_a,
            code_b=request.code_b,
            api_name="/predict_similarity",
        )

        result = normalize_result(result)

        return {
            "success": True,
            **result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("Hugging Face similarity prediction failed")

        raise HTTPException(
            status_code=502,
            detail=f"Similarity Space request failed: {str(exc)}",
        ) from exc
