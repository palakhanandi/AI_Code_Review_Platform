
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import get_settings
from app.database import init_db
from app.routers import auth, github, review, similarity
from app.services.ml.inference import check_similarity_model_package


# Logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app")

settings = get_settings()

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[settings.RATE_LIMIT_DEFAULT]
)


# FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Hybrid AI Code Review & Bug Prediction Platform. Combines a fine-tuned "
        "CodeBERT defect-prediction model with Gemini-powered contextual code "
        "review over GitHub pull requests."
    ),
    version="1.0.0",
)


# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# HTTP exception handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(
        "HTTPException on %s %s: %s",
        request.method,
        request.url.path,
        exc.detail
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )


# General exception handler
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled exception on %s %s",
        request.method,
        request.url.path
    )

    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred."}
    )


# Application startup
@app.on_event("startup")
def on_startup():
    init_db()

    logger.info("Starting similarity model diagnostics...")

    try:
        check_similarity_model_package()
    except Exception:
        logger.exception("Similarity model diagnostic failed")

    logger.info(
        "%s starting up (environment=%s)",
        settings.APP_NAME,
        settings.ENVIRONMENT
    )


# Health endpoints
@app.get("/", tags=["Health"])
def root():
    return {
        "status": "ok",
        "app": settings.APP_NAME
    }


@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "healthy"
    }


# API routers
app.include_router(
    auth.router,
    prefix=settings.API_V1_PREFIX
)

app.include_router(
    github.router,
    prefix=settings.API_V1_PREFIX
)

app.include_router(
    review.router,
    prefix=settings.API_V1_PREFIX
)

app.include_router(
    similarity.router,
    prefix="/api/v1"
)
