import os

from fastapi import FastAPI, Depends
from utils.admin import require_admin_metrics
from fastapi.middleware.cors import CORSMiddleware

from auth.routes import router as auth_router
from notes.routes import router as notes_router
import db.models  # registers models for Alembic metadata
from utils.responses import success_response
import logging
import time
import uuid
import json
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from utils.metrics import track_request, get_metrics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "path": request.url.path,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "Validation error",
            "details": exc.errors(),
            "path": request.url.path,
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error on {request.method} {request.url.path}")

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "path": request.url.path,
        },
    )

# ✅ ADD IT RIGHT BELOW THIS
@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    start_time = time.time()

    try:
        response = await call_next(request)
        status_code = response.status_code
    except Exception:
        duration = round((time.time() - start_time) * 1000, 2)

        logger.exception(json.dumps({
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": "ERROR",
            "duration_ms": duration,
        }))
        raise

    duration = round((time.time() - start_time) * 1000, 2)

    response.headers["X-Request-ID"] = request_id

    track_request(
    request.url.path,
    response.status_code,
)

    logger.info(json.dumps({
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "status": status_code,
        "duration_ms": duration,
    }))

    return response

frontend_url = os.getenv("FRONTEND_URL")

allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
    "http://localhost:3002",
    "http://127.0.0.1:3002",
]

if frontend_url:
    allowed_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    auth_router,
    prefix="/api/v1",
    tags=["auth"],
)

app.include_router(
    notes_router,
    prefix="/api/v1",
    tags=["notes"],
)

@app.on_event("startup")
def startup_event():
    logger.info("FastAPI app started successfully")


@app.get("/")
def read_root():
    return success_response(
        data={"message": "Hello from FastAPI"},
    )


@app.get("/health")
def health():
    return success_response(
        data={"status": "ok"},
        message="Service healthy",
    )


@app.get("/metrics")
def metrics(
    current_user=Depends(require_admin_metrics),
):
    return success_response(
        data=get_metrics(),
        message="Metrics collected",
    )