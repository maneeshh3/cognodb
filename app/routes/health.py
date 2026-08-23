"""Health check route for TechGraph and CognoDB connectivity."""
import datetime
from fastapi import APIRouter, Response, status
from app.config import get_settings
from app.db.connection import verify_connection
from app.models.schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Check service and CognoDB health")
def get_health(response: Response) -> HealthResponse:
    """
    Verifies that the application is running and tests live connectivity to CognoDB.
    Returns 200 when healthy, or 200/503 degraded status if CognoDB is unreachable.
    """
    settings = get_settings()
    is_healthy, error_msg = verify_connection()
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    if is_healthy:
        return HealthResponse(
            status="healthy",
            database="connected",
            database_uri=settings.cognodb_uri,
            message="CognoDB connection active and responsive",
            timestamp=now_iso,
            version=settings.app_version,
        )
    else:
        # Set 200 with degraded state so frontend can load smoothly and show the status badge
        return HealthResponse(
            status="degraded",
            database="unavailable",
            database_uri=settings.cognodb_uri if settings.has_credentials else None,
            message=error_msg or "CognoDB instance is currently unreachable",
            timestamp=now_iso,
            version=settings.app_version,
        )
