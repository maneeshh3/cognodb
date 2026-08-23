"""Explainable graph recommendations routes."""
from fastapi import APIRouter, HTTPException, Query, status
from app.exceptions import DatabaseUnavailableError, DatabaseQueryError
from app.models.schemas import RecommendationResponse
from app.services.graph_service import GraphService

router = APIRouter(tags=["Recommendations"])


@router.get("/recommendations/{technology}", response_model=RecommendationResponse, summary="Get explainable tech recommendations")
def get_recommendations(
    technology: str,
    limit: int = Query(8, ge=1, le=25, description="Max recommendations to return"),
) -> RecommendationResponse:
    """Returns top companion technologies with transparent graph reasoning paths."""
    try:
        return GraphService.get_recommendations(tech_name=technology, limit=limit)
    except DatabaseUnavailableError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"CognoDB is unavailable: {e.message}"
        )
    except DatabaseQueryError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Recommendation query failed: {e.message}"
        )
