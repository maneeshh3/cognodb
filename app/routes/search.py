"""Search and entity retrieval routes for TechGraph."""
from typing import Optional
from fastapi import APIRouter, Query
from app.models.schemas import SearchResponse, SubgraphResponse
from app.services.graph_service import GraphService

router = APIRouter(tags=["Search & Entities"])


@router.get("/search", response_model=SearchResponse, summary="Search entities across labels")
def search_entities(
    q: str = Query(..., min_length=1, description="Search query string"),
    label: Optional[str] = Query(None, description="Optional node label filter (Technology, Project, Skill, etc.)"),
    limit: int = Query(25, ge=1, le=100, description="Max results to return"),
) -> SearchResponse:
    """Performs parameterized search across all entity categories."""
    return GraphService.search(query=q, label_filter=label, limit=limit)


@router.get("/entities/{entity_id}", response_model=SubgraphResponse, summary="Get 1-hop ego network for an entity")
def get_entity_ego_network(entity_id: str) -> SubgraphResponse:
    """Returns the 1-hop neighborhood (nodes and typed relationships) for a given entity."""
    return GraphService.get_ego_network(entity_name=entity_id)


@router.get("/entity/{type}/{name}", response_model=SubgraphResponse, summary="Get entity by type and name")
def get_entity_by_type_and_name(type: str, name: str) -> SubgraphResponse:
    """Alternative REST endpoint to get entity neighborhood by type and name."""
    return GraphService.get_ego_network(entity_name=name)
