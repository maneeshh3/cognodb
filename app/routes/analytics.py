"""Graph analytics routes: Domain Bridges, Blast Radius Impact, and Ecosystem Overlaps."""
from typing import Optional
from fastapi import APIRouter, Query
from app.models.schemas import BridgeResponse, EcosystemResponse, ImpactAnalysisResponse
from app.services.graph_service import GraphService

router = APIRouter(prefix="/analytics", tags=["Graph Analytics"])


@router.get("/bridges", response_model=BridgeResponse, summary="Find technologies bridging two domains")
def get_domain_bridges(
    domain_a: str = Query("Artificial Intelligence", description="First domain name"),
    domain_b: str = Query("Cloud & DevOps", description="Second domain name"),
    limit: int = Query(10, ge=1, le=50, description="Max bridge nodes to return"),
) -> BridgeResponse:
    """Discovers technology nodes that connect two distinct domains through shared projects."""
    return GraphService.get_domain_bridges(
        domain_a=domain_a,
        domain_b=domain_b,
        limit=limit,
    )


@router.get("/ecosystems", response_model=EcosystemResponse, summary="Get project stack overlaps and Jaccard similarity")
def get_ecosystems(
    limit: int = Query(15, ge=1, le=50, description="Max ecosystem pairs to return"),
) -> EcosystemResponse:
    """Calculates pairwise project technology stack overlap and Jaccard similarity metrics."""
    return GraphService.get_ecosystem_clusters(limit=limit)


@router.get("/impact/{technology}", response_model=ImpactAnalysisResponse, summary="Analyze architectural blast radius of deprecation/change")
def get_impact_analysis(technology: str) -> ImpactAnalysisResponse:
    """Traces downstream ripple effect across dependent libraries, production projects, skills, and roles."""
    return GraphService.get_blast_radius(tech_name=technology)
