"""Cypher query showcase and safe runner endpoints for interview demo."""
import time
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.db.connection import get_session
from app.db import queries
from app.exceptions import DatabaseUnavailableError, DatabaseQueryError
from app.models.schemas import CypherQueryShowcaseItem
from app.services.graph_service import GraphService

router = APIRouter(prefix="/cypher", tags=["Cypher Showcase & Lab"])


class QueryRunRequest(BaseModel):
    query_id: str
    params: Optional[Dict[str, Any]] = None


class QueryRunResponse(BaseModel):
    query_id: str
    title: str
    cypher: str
    params_used: Dict[str, Any]
    execution_time_ms: float
    record_count: int
    records: List[Dict[str, Any]]
    why_relational_awkward: str


# Mapping query ID to actual parameterized queries and default params
SHOWCASE_QUERY_MAP = {
    "search": (
        queries.SEARCH_ENTITIES,
        {"query": "Python", "labelFilter": "", "limit": 10},
        "1. Multi-Entity Parameterized Search",
        "In relational SQL, searching across 6 different entity tables requires 6 separate SELECTs with UNION ALL and slow string pattern matching."
    ),
    "ego_network": (
        queries.GET_EGO_NETWORK,
        {"entity_name": "FastAPI", "entity_id": "FastAPI"},
        "2. Direct Ego Network (1-Hop Neighborhood)",
        "In SQL, fetching all polymorphic relationships requires joining through 8 different foreign-key / junction tables simultaneously."
    ),
    "co_occurrence": (
        queries.GET_TECH_CO_OCCURRENCE,
        {"tech_name": "FastAPI", "limit": 8},
        "3. Multi-Hop Tech Co-Occurrence (2 Hops)",
        "Requires multiple joins on project_technology junction tables, GROUP BY, and self-joins that degrade quadratically as project records increase."
    ),
    "recommendations": (
        queries.GET_EXPLAINABLE_RECOMMENDATIONS,
        {"tech_name": "PyTorch", "limit": 5},
        "4. Explainable Collaborative Graph Recommendations",
        "Combines heterogeneous graph signals across 4 distinct entity layers. In SQL, this requires 5 CTEs, multiple Cartesian joins, and complex NULL coalesce logic."
    ),
    "shortest_path": (
        queries.GET_SHORTEST_PATH,
        {"source_name": "PyTorch", "target_name": "FastAPI"},
        "5. Shortest Path & Relationship Discovery",
        "Relational SQL cannot express shortest-path traversals natively without slow recursive CTEs with cycle detection."
    ),
    "domain_bridges": (
        queries.GET_DOMAIN_BRIDGES,
        {"domain_a": "Artificial Intelligence", "domain_b": "Cloud & DevOps", "limit": 6},
        "6. Cross-Domain Bridge Detection",
        "Requires joining Domain -> Project -> Tech <- Project <- Domain across 5 tables with dual domain filters and aggregation."
    ),
    "shared_ecosystems": (
        queries.GET_SHARED_ECOSYSTEMS,
        {"limit": 10},
        "7. Shared Ecosystems & Stack Similarity",
        "Computing pairwise Jaccard set similarity across all projects in SQL requires full cross-joins with set aggregation that explode at scale."
    ),
    "blast_radius": (
        queries.GET_BLAST_RADIUS_IMPACT,
        {"tech_name": "Kafka"},
        "8. Architectural Blast Radius & Impact Analysis",
        "Requires traversing 4 distinct hierarchy directions (dependencies, projects, skills, roles). In SQL, this requires 4 separate queries or a large, fragile UNION join."
    ),
    "graph_stats": (
        queries.GET_GRAPH_STATS,
        {},
        "9. Global Graph Statistics & Degree Centrality",
        "Requires querying information_schema, all individual tables, and all foreign-key tables separately, followed by manual collation."
    ),
    "relational_awkward": (
        queries.RELATIONALLY_AWKWARD_QUERY,
        {"source_tech": "React", "target_tech": "PostgreSQL", "limit": 5},
        "10. Arbitrary Variable-Length Path Exploration",
        "In relational databases, variable-length path matching with arbitrary intermediate entity types requires complex recursive Common Table Expressions (WITH RECURSIVE) with manual array tracking for loop prevention."
    ),
}


@router.get("/showcase", response_model=List[CypherQueryShowcaseItem], summary="Get Cypher showcase catalog")
def get_cypher_showcase() -> List[CypherQueryShowcaseItem]:
    """Returns the showcase catalog of all 10 core Cypher queries with SQL comparison."""
    return GraphService.get_showcase_queries()


@router.post("/execute", response_model=QueryRunResponse, summary="Execute a preset Cypher showcase query")
def execute_showcase_query(req: QueryRunRequest) -> QueryRunResponse:
    """Safely executes one of the preset Cypher queries with parameters against CognoDB."""
    if req.query_id not in SHOWCASE_QUERY_MAP:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown query_id '{req.query_id}'. Available: {list(SHOWCASE_QUERY_MAP.keys())}"
        )

    cypher_tmpl, default_params, title, why_sql = SHOWCASE_QUERY_MAP[req.query_id]
    params = dict(default_params)
    if req.params:
        params.update(req.params)

    try:
        t0 = time.perf_counter()
        records: List[Dict[str, Any]] = []

        with get_session() as session:
            result = session.run(cypher_tmpl, **params)
            for record in result:
                # Convert Neo4j record to serializable dict
                record_dict = {}
                for key, val in record.items():
                    # Handle internal Neo4j types if any
                    record_dict[key] = val
                records.append(record_dict)

        t1 = time.perf_counter()
        exec_ms = round((t1 - t0) * 1000.0, 2)

        return QueryRunResponse(
            query_id=req.query_id,
            title=title,
            cypher=cypher_tmpl.strip(),
            params_used=params,
            execution_time_ms=exec_ms,
            record_count=len(records),
            records=records,
            why_relational_awkward=why_sql,
        )
    except DatabaseUnavailableError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"CognoDB is unavailable: {e.message}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cypher execution failed: {str(e)}"
        )
