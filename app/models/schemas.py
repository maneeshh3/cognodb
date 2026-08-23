"""Pydantic data models and API schemas for TechGraph."""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class NodeModel(BaseModel):
    """Represents a node in the graph."""
    id: str
    name: str
    label: str  # Primary label: Technology, Project, Domain, Skill, Role, Company, Language, Framework, Library
    labels: List[str] = Field(default_factory=list)
    description: Optional[str] = None
    category: Optional[str] = None
    properties: Dict[str, Any] = Field(default_factory=dict)


class EdgeModel(BaseModel):
    """Represents a relationship in the graph."""
    id: str
    source: str
    target: str
    type: str  # USES, BUILT_WITH, DEPENDS_ON, RELATED_TO, BELONGS_TO, REQUIRES_SKILL, REQUIRES, etc.
    properties: Dict[str, Any] = Field(default_factory=dict)


class SubgraphResponse(BaseModel):
    """Represents a graph structure with nodes and edges for visualization."""
    nodes: List[NodeModel]
    edges: List[EdgeModel]
    center_id: Optional[str] = None
    total_nodes: int = 0
    total_edges: int = 0


class SearchResultItem(BaseModel):
    """Represents an individual search match."""
    id: str
    name: str
    label: str
    category: Optional[str] = None
    description: Optional[str] = None
    degree: int = 0
    match_score: float = 1.0


class SearchResponse(BaseModel):
    """Search endpoint response."""
    query: str
    total: int
    results: List[SearchResultItem]


class PathResult(BaseModel):
    """Represents a single discovered path between two graph entities."""
    length: int
    nodes: List[NodeModel]
    edges: List[EdgeModel]
    explanation: str


class PathResponse(BaseModel):
    """Response containing discovered paths between source and target entities."""
    source_name: str
    target_name: str
    paths_found: int
    paths: List[PathResult]


class RecommendationItem(BaseModel):
    """An explainable graph recommendation item."""
    name: str
    label: str
    category: Optional[str] = None
    description: Optional[str] = None
    score: float
    reasons: List[str] = Field(default_factory=list)
    shared_projects: List[str] = Field(default_factory=list)
    shared_skills: List[str] = Field(default_factory=list)
    path_trail: List[str] = Field(default_factory=list)


class RecommendationResponse(BaseModel):
    """Response containing graph-native explainable recommendations."""
    target_entity: str
    target_label: str
    total: int
    recommendations: List[RecommendationItem]


class ImpactItem(BaseModel):
    """An entity impacted by an architectural change or deprecation."""
    id: str
    name: str
    label: str
    relationship: str
    hop_level: int
    severity: str  # critical, high, medium, low
    context: Optional[str] = None


class ImpactAnalysisResponse(BaseModel):
    """Blast radius & impact analysis response."""
    target_entity: str
    target_label: str
    total_affected_projects: int
    total_affected_skills: int
    total_affected_roles: int
    total_affected_technologies: int
    impacts: List[ImpactItem]
    summary: str


class BridgeItem(BaseModel):
    """A technology acting as a cross-domain bridge."""
    name: str
    category: Optional[str] = None
    description: Optional[str] = None
    domain_a: str
    domain_b: str
    relevance_a: float = 1.0
    relevance_b: float = 1.0
    bridge_score: float = 1.0
    connecting_projects: List[str] = Field(default_factory=list)


class BridgeResponse(BaseModel):
    """Domain bridge analysis response."""
    domain_a: str
    domain_b: str
    total_bridges: int
    bridges: List[BridgeItem]


class EcosystemClusterItem(BaseModel):
    """Shared technology stack overlap between projects."""
    project_a: str
    project_b: str
    domain_a: Optional[str] = None
    domain_b: Optional[str] = None
    shared_technologies: List[str]
    overlap_count: int
    jaccard_similarity: float


class EcosystemResponse(BaseModel):
    """Ecosystem stack overlap response."""
    total_pairs: int
    clusters: List[EcosystemClusterItem]


class HubItem(BaseModel):
    """Degree centrality hub in the graph."""
    name: str
    label: str
    category: Optional[str] = None
    connections_count: int
    top_relations: List[str] = Field(default_factory=list)


class StatsResponse(BaseModel):
    """Global graph database statistics."""
    total_nodes: int
    total_relationships: int
    node_counts: Dict[str, int]
    relationship_counts: Dict[str, int]
    top_hubs: List[HubItem]
    graph_density_estimate: float


class HealthResponse(BaseModel):
    """System and CognoDB database health status."""
    status: str  # healthy, degraded
    database: str  # connected, unavailable
    database_uri: Optional[str] = None
    message: Optional[str] = None
    timestamp: str
    version: str


class CypherQueryRequest(BaseModel):
    """Request for running preset/custom parameterized Cypher queries."""
    query_id: str
    params: Optional[Dict[str, Any]] = None


class CypherQueryShowcaseItem(BaseModel):
    """Metadata and explanation for a showcase query."""
    id: str
    title: str
    category: str
    cypher: str
    params_example: Dict[str, Any]
    explanation: str
    why_relational_awkward: str
    multihop_depth: Optional[str] = None
