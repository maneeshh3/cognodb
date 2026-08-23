"""Main FastAPI application entrypoint for TechGraph."""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import get_settings
from app.db.connection import close_driver, verify_connection
from app.exceptions import (
    TechGraphException,
    DatabaseUnavailableError,
    EntityNotFoundError,
    PathNotFoundError,
)
from app.routes import (
    health_router,
    stats_router,
    search_router,
    graph_router,
    path_router,
    recommendations_router,
    analytics_router,
    cypher_lab_router,
)

# Setup logging
settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("techgraph")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle management."""
    logger.info(f"Starting {settings.app_name} v{settings.app_version} (env: {settings.app_env})")
    
    # Check database connectivity asynchronously on startup without blocking
    try:
        is_healthy, msg = verify_connection()
        if is_healthy:
            logger.info("Successfully established connection to CognoDB.")
        else:
            logger.warning(f"CognoDB starting in degraded mode: {msg}")
    except Exception as e:
        logger.warning(f"CognoDB connectivity check failed at startup: {e}")

    yield

    # Clean up connections on shutdown
    logger.info("Shutting down TechGraph...")
    close_driver()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="TechGraph — Technology & Project Relationship Explorer powered by CognoDB",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Enable CORS for browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Locate base directories
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

# Mount static files directory if it exists
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


# Exception Handlers
@app.exception_handler(DatabaseUnavailableError)
async def database_unavailable_handler(request: Request, exc: DatabaseUnavailableError):
    logger.error(f"Database unavailable exception: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "error": "DatabaseUnavailable",
            "message": exc.message,
            "status": "degraded",
        },
    )


@app.exception_handler(EntityNotFoundError)
async def entity_not_found_handler(request: Request, exc: EntityNotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"error": "EntityNotFound", "message": exc.message},
    )


@app.exception_handler(PathNotFoundError)
async def path_not_found_handler(request: Request, exc: PathNotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"error": "PathNotFound", "message": exc.message},
    )


@app.exception_handler(TechGraphException)
async def generic_techgraph_handler(request: Request, exc: TechGraphException):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": exc.__class__.__name__, "message": exc.message, "details": exc.details},
    )


# Mount API routers
app.include_router(health_router, prefix="/api")
app.include_router(stats_router, prefix="/api")
app.include_router(search_router, prefix="/api")
app.include_router(graph_router, prefix="/api")
app.include_router(path_router, prefix="/api")
app.include_router(recommendations_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(cypher_lab_router, prefix="/api")


# Frontend UI Route
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def read_root(request: Request):
    """Renders the main TechGraph single-page application dashboard."""
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "env": settings.app_env,
        },
    )
