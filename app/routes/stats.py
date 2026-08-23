"""Global statistics routes for TechGraph."""
from fastapi import APIRouter, HTTPException, status
from app.exceptions import DatabaseUnavailableError, DatabaseQueryError
from app.models.schemas import StatsResponse
from app.services.graph_service import GraphService

router = APIRouter(tags=["Statistics"])


@router.get("/stats", response_model=StatsResponse, summary="Get global graph statistics and hubs")
def get_stats() -> StatsResponse:
    """Returns total node counts by label, relationship counts by type, and degree centrality hubs."""
    try:
        return GraphService.get_stats()
    except DatabaseUnavailableError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"CognoDB is unavailable: {e.message}"
        )
    except DatabaseQueryError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database query error: {e.message}"
        )
