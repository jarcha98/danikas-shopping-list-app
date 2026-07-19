import os

from fastapi import FastAPI, Depends
from utils.admin import require_admin_metrics
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler

from auth.routes import router as auth_router
from list_items.routes import router as list_items_router
from list_items.price_scheduler import run_scheduled_daily_summaries, run_scheduled_price_checks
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

price_check_scheduler: BackgroundScheduler | None = None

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

app.include_router(
    list_items_router,
    prefix="/api/v1",
    tags=["list-items"],
)

@app.on_event("startup")
def startup_event():
    global price_check_scheduler

    logger.info("FastAPI app started successfully")

    if os.getenv("PRICE_CHECK_ENABLED", "false").lower() in ("1", "true", "yes"):
        hours = float(os.getenv("PRICE_CHECK_INTERVAL_HOURS", "24"))
        price_check_scheduler = BackgroundScheduler()
        price_check_scheduler.add_job(
            run_scheduled_price_checks,
            "interval",
            hours=hours,
            id="price_check",
            replace_existing=True,
        )
        price_check_scheduler.start()
        logger.info("Price check scheduler started (every %s hours)", hours)

    if os.getenv("DAILY_SUMMARY_ENABLED", "true").lower() in ("1", "true", "yes"):
        summary_hour = int(os.getenv("DAILY_SUMMARY_HOUR_UTC", "20"))
        if price_check_scheduler is None:
            price_check_scheduler = BackgroundScheduler()
        price_check_scheduler.add_job(
            run_scheduled_daily_summaries,
            "cron",
            hour=summary_hour,
            id="daily_deal_summary",
            replace_existing=True,
        )
        if not price_check_scheduler.running:
            price_check_scheduler.start()
        logger.info("Daily deal summary scheduled at %s:00 UTC", summary_hour)


@app.on_event("shutdown")
def shutdown_event():
    if price_check_scheduler:
        price_check_scheduler.shutdown(wait=False)


@app.get("/")
def read_root():
    return success_response(
        data={"app": "shopping-list", "message": "Shopping List API"},
    )


@app.get("/health")
def health():
    return success_response(
        data={"app": "shopping-list", "status": "ok"},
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