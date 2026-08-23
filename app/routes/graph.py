"""Graph visualization and exploration routes."""
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status
from app.exceptions import DatabaseUnavailableError, DatabaseQueryError
from app.models.schemas import SubgraphResponse
from app.services.graph_service import GraphService

router = APIRouter(tags=["Graph Exploration"])


@router.get("/graph/explore", response_model=SubgraphResponse, summary="Get exploration subgraph for canvas")
def explore_graph(
    label: Optional[str] = Query(None, description="Filter by node label"),
    category: Optional[str] = Query(None, description="Filter by category"),
    limit: int = Query(150, ge=10, le=500, description="Max nodes/edges to sample"),
) -> SubgraphResponse:
    """Returns a connected subgraph suitable for rendering on the interactive network canvas."""
    try:
        return GraphService.get_exploration_subgraph(
            label_filter=label,
            category=category,
            limit=limit,
        )
    except DatabaseUnavailableError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"CognoDB is unavailable: {e.message}"
        )
    except DatabaseQueryError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Graph exploration query failed: {e.message}"
        )
