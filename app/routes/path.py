"""Shortest path and relationship discovery routes."""
from fastapi import APIRouter, Query
from app.models.schemas import PathResponse
from app.services.graph_service import GraphService

router = APIRouter(tags=["Path Discovery"])


@router.get("/path", response_model=PathResponse, summary="Find shortest path between two graph entities")
def find_path(
    source: str = Query(..., min_length=1, description="Source entity name"),
    target: str = Query(..., min_length=1, description="Target entity name"),
) -> PathResponse:
    """Discovers the shortest path between source and target entities with step-by-step explanation."""
    return GraphService.find_shortest_path(source_name=source, target_name=target)
