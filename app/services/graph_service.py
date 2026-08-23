"""Graph service layer containing business logic and query execution orchestrators."""
import logging
from typing import Any, Dict, List, Optional
from neo4j.exceptions import Neo4jError

from app.db.connection import get_session
from app.db import queries
from app.exceptions import (
    DatabaseUnavailableError,
    DatabaseQueryError,
    EntityNotFoundError,
    PathNotFoundError,
)
from app.models.schemas import (
    NodeModel,
    EdgeModel,
    SubgraphResponse,
    SearchResultItem,
    SearchResponse,
    PathResult,
    PathResponse,
    RecommendationItem,
    RecommendationResponse,
    ImpactItem,
    ImpactAnalysisResponse,
    BridgeItem,
    BridgeResponse,
    EcosystemClusterItem,
    EcosystemResponse,
    HubItem,
    StatsResponse,
    CypherQueryShowcaseItem,
)

logger = logging.getLogger("techgraph.service")


class GraphService:
    """Service layer orchestrating graph queries and data transformations."""

    @staticmethod
    def search(
        query: str,
        label_filter: Optional[str] = None,
        limit: int = 25
    ) -> SearchResponse:
        """Search across all entity labels using parameterized openCypher."""
        if not query or not query.strip():
            return SearchResponse(query="", total=0, results=[])

        clean_query = query.strip()
        try:
            with get_session() as session:
                result = session.run(
                    queries.SEARCH_ENTITIES,
                    query=clean_query,
                    labelFilter=label_filter or "",
                    limit=limit,
                )
                items: List[SearchResultItem] = []
                for record in result:
                    props = record.get("properties") or {}
                    items.append(
                        SearchResultItem(
                            id=str(record.get("id")),
                            name=str(record.get("name")),
                            label=str(record.get("primary_label") or "Entity"),
                            category=record.get("category"),
                            description=record.get("description") or props.get("description"),
                            degree=int(record.get("degree") or 0),
                            match_score=float(record.get("match_score") or 1.0),
                        )
                    )
                return SearchResponse(query=clean_query, total=len(items), results=items)
        except DatabaseUnavailableError:
            raise
        except Exception as e:
            logger.error(f"Search query error for query='{clean_query}': {e}")
            raise DatabaseQueryError(f"Failed to execute search: {str(e)}")

    @staticmethod
    def get_ego_network(entity_name: str) -> SubgraphResponse:
        """Fetch 1-hop ego network (direct relationships) around an entity."""
        try:
            with get_session() as session:
                result = session.run(
                    queries.GET_EGO_NETWORK,
                    entity_id=entity_name,
                    entity_name=entity_name,
                )
                nodes_dict: Dict[str, NodeModel] = {}
                edges_list: List[EdgeModel] = []
                center_id = None

                for record in result:
                    c_id = str(record["center_id"])
                    c_name = str(record["center_name"])
                    center_id = c_id
                    
                    if c_id not in nodes_dict:
                        c_labels = list(record["center_labels"] or ["Entity"])
                        c_props = dict(record["center_props"] or {})
                        nodes_dict[c_id] = NodeModel(
                            id=c_id,
                            name=c_name,
                            label=c_labels[0] if c_labels else "Entity",
                            labels=c_labels,
                            category=c_props.get("category"),
                            description=c_props.get("description"),
                            properties=c_props,
                        )

                    n_id = record.get("neighbor_id")
                    if n_id:
                        n_id_str = str(n_id)
                        if n_id_str not in nodes_dict:
                            n_labels = list(record.get("neighbor_labels") or ["Entity"])
                            n_props = dict(record.get("neighbor_props") or {})
                            nodes_dict[n_id_str] = NodeModel(
                                id=n_id_str,
                                name=str(record.get("neighbor_name") or n_id_str),
                                label=n_labels[0] if n_labels else "Entity",
                                labels=n_labels,
                                category=n_props.get("category"),
                                description=n_props.get("description"),
                                properties=n_props,
                            )

                        rel_type = record.get("rel_type") or "RELATED_TO"
                        is_outbound = record.get("is_outbound", True)
                        source_id = c_id if is_outbound else n_id_str
                        target_id = n_id_str if is_outbound else c_id
                        edge_id = f"{source_id}->{rel_type}->{target_id}"

                        edges_list.append(
                            EdgeModel(
                                id=edge_id,
                                source=source_id,
                                target=target_id,
                                type=rel_type,
                                properties=dict(record.get("rel_props") or {}),
                            )
                        )

                if not nodes_dict:
                    raise EntityNotFoundError(f"Entity '{entity_name}' was not found in the graph.")

                return SubgraphResponse(
                    nodes=list(nodes_dict.values()),
                    edges=edges_list,
                    center_id=center_id,
                    total_nodes=len(nodes_dict),
                    total_edges=len(edges_list),
                )
        except (DatabaseUnavailableError, EntityNotFoundError):
            raise
        except Exception as e:
            logger.error(f"Error fetching ego network for '{entity_name}': {e}")
            raise DatabaseQueryError(f"Failed to fetch ego network: {str(e)}")

    @staticmethod
    def get_exploration_subgraph(
        label_filter: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 150
    ) -> SubgraphResponse:
        """Fetch general graph nodes and relationships for the global interactive canvas."""
        try:
            with get_session() as session:
                result = session.run(
                    queries.GET_EXPLORATION_SUBGRAPH,
                    labelFilter=label_filter or "",
                    category=category or "",
                    limit=limit,
                )
                record = result.single()
                if not record:
                    return SubgraphResponse(nodes=[], edges=[], total_nodes=0, total_edges=0)

                nodes_dict: Dict[str, NodeModel] = {}
                
                # Combine source and target nodes
                for node_data in (record["source_nodes"] or []) + (record["target_nodes"] or []):
                    if not node_data:
                        continue
                    n_id = str(node_data.get("id"))
                    if n_id not in nodes_dict:
                        labels = list(node_data.get("labels") or ["Entity"])
                        props = dict(node_data.get("properties") or {})
                        nodes_dict[n_id] = NodeModel(
                            id=n_id,
                            name=str(node_data.get("name") or n_id),
                            label=str(node_data.get("label") or (labels[0] if labels else "Entity")),
                            labels=labels,
                            category=node_data.get("category") or props.get("category"),
                            description=node_data.get("description") or props.get("description"),
                            properties=props,
                        )

                edges_list: List[EdgeModel] = []
                for edge_data in record.get("edges") or []:
                    if not edge_data:
                        continue
                    s_id = str(edge_data.get("source"))
                    t_id = str(edge_data.get("target"))
                    if s_id in nodes_dict and t_id in nodes_dict:
                        edges_list.append(
                            EdgeModel(
                                id=str(edge_data.get("id")),
                                source=s_id,
                                target=t_id,
                                type=str(edge_data.get("type")),
                                properties=dict(edge_data.get("properties") or {}),
                            )
                        )

                return SubgraphResponse(
                    nodes=list(nodes_dict.values()),
                    edges=edges_list,
                    total_nodes=len(nodes_dict),
                    total_edges=len(edges_list),
                )
        except DatabaseUnavailableError:
            raise
        except Exception as e:
            logger.error(f"Error fetching exploration subgraph: {e}")
            raise DatabaseQueryError(f"Failed to fetch exploration graph: {str(e)}")

    @staticmethod
    def find_shortest_path(source_name: str, target_name: str) -> PathResponse:
        """Find the shortest relationship path between two entities and generate natural explanation."""
        if not source_name or not target_name:
            raise DatabaseQueryError("Both source and target entity names are required.")

        try:
            with get_session() as session:
                result = session.run(
                    queries.GET_SHORTEST_PATH,
                    source_name=source_name,
                    target_name=target_name,
                )
                record = result.single()

                if not record or not record.get("nodes"):
                    # Try finding via all paths fallback
                    all_result = session.run(
                        queries.GET_ALL_PATHS,
                        source_name=source_name,
                        target_name=target_name,
                        limit=1,
                    )
                    record = all_result.single()

                if not record or not record.get("nodes"):
                    raise PathNotFoundError(
                        f"No connecting path found between '{source_name}' and '{target_name}' within 6 hops."
                    )

                raw_nodes = record["nodes"]
                raw_edges = record["edges"]

                nodes = [
                    NodeModel(
                        id=str(n["id"]),
                        name=str(n["name"]),
                        label=str(n["label"] or "Entity"),
                        labels=list(n.get("labels") or []),
                        category=n.get("category"),
                        description=n.get("description"),
                        properties=dict(n.get("properties") or {}),
                    )
                    for n in raw_nodes
                ]

                edges = [
                    EdgeModel(
                        id=str(e["id"]),
                        source=str(e["source"]),
                        target=str(e["target"]),
                        type=str(e["type"]),
                        properties=dict(e.get("properties") or {}),
                    )
                    for e in raw_edges
                ]

                # Construct natural language explanation
                steps = []
                for i in range(len(nodes) - 1):
                    n1 = nodes[i]
                    n2 = nodes[i + 1]
                    edge = edges[i] if i < len(edges) else None
                    rel_type = edge.type if edge else "CONNECTED_TO"
                    steps.append(f"**{n1.name}** ({n1.label}) —[{rel_type}]→ **{n2.name}** ({n2.label})")

                explanation = f"Connection found in {len(nodes) - 1} hops: " + " ➔ ".join(steps)

                path_res = PathResult(
                    length=len(nodes) - 1,
                    nodes=nodes,
                    edges=edges,
                    explanation=explanation,
                )

                return PathResponse(
                    source_name=source_name,
                    target_name=target_name,
                    paths_found=1,
                    paths=[path_res],
                )
        except (DatabaseUnavailableError, PathNotFoundError):
            raise
        except Exception as e:
            logger.error(f"Error computing shortest path between '{source_name}' and '{target_name}': {e}")
            raise DatabaseQueryError(f"Failed to compute path: {str(e)}")

    @staticmethod
    def get_recommendations(tech_name: str, limit: int = 8) -> RecommendationResponse:
        """Graph-native explainable technology recommendations."""
        try:
            with get_session() as session:
                result = session.run(
                    queries.GET_EXPLAINABLE_RECOMMENDATIONS,
                    tech_name=tech_name,
                    limit=limit,
                )
                recs: List[RecommendationItem] = []
                for record in result:
                    rec_name = str(record["name"])
                    shared_projs = list(record.get("shared_projects") or [])
                    shared_skills = list(record.get("shared_skills") or [])
                    shared_domains = list(record.get("shared_domains") or [])

                    reasons = []
                    trail = [tech_name]
                    if shared_projs:
                        projs_str = ", ".join(f"'{p}'" for p in shared_projs[:2])
                        reasons.append(f"Co-utilized in production projects: {projs_str}")
                        trail.extend(["[Projects]", shared_projs[0]])
                    if shared_domains:
                        reasons.append(f"Shares ecosystem domain: '{shared_domains[0]}'")
                    if shared_skills:
                        skills_str = ", ".join(f"'{s}'" for s in shared_skills[:2])
                        reasons.append(f"Shares core developer competencies: {skills_str}")
                    
                    trail.append(rec_name)

                    recs.append(
                        RecommendationItem(
                            name=rec_name,
                            label=str(record.get("label") or "Technology"),
                            category=record.get("category"),
                            description=record.get("description"),
                            score=round(float(record.get("score") or 1.0), 2),
                            reasons=reasons,
                            shared_projects=shared_projs,
                            shared_skills=shared_skills,
                            path_trail=trail,
                        )
                    )

                return RecommendationResponse(
                    target_entity=tech_name,
                    target_label="Technology",
                    total=len(recs),
                    recommendations=recs,
                )
        except DatabaseUnavailableError:
            raise
        except Exception as e:
            logger.error(f"Error computing recommendations for '{tech_name}': {e}")
            raise DatabaseQueryError(f"Failed to generate recommendations: {str(e)}")

    @staticmethod
    def get_domain_bridges(domain_a: str, domain_b: str, limit: int = 10) -> BridgeResponse:
        """Find technology bridge nodes connecting two domains."""
        try:
            with get_session() as session:
                result = session.run(
                    queries.GET_DOMAIN_BRIDGES,
                    domain_a=domain_a,
                    domain_b=domain_b,
                    limit=limit,
                )
                bridges: List[BridgeItem] = []
                for record in result:
                    bridges.append(
                        BridgeItem(
                            name=str(record["name"]),
                            category=record.get("category"),
                            description=record.get("description"),
                            domain_a=domain_a,
                            domain_b=domain_b,
                            relevance_a=float(record.get("relevance_a") or 1.0),
                            relevance_b=float(record.get("relevance_b") or 1.0),
                            bridge_score=float(record.get("bridge_score") or 1.0),
                            connecting_projects=list(record.get("connecting_projects") or []),
                        )
                    )

                return BridgeResponse(
                    domain_a=domain_a,
                    domain_b=domain_b,
                    total_bridges=len(bridges),
                    bridges=bridges,
                )
        except DatabaseUnavailableError:
            raise
        except Exception as e:
            logger.error(f"Error computing domain bridges between '{domain_a}' and '{domain_b}': {e}")
            raise DatabaseQueryError(f"Failed to compute domain bridges: {str(e)}")

    @staticmethod
    def get_ecosystem_clusters(limit: int = 15) -> EcosystemResponse:
        """Find projects with shared technology stacks and Jaccard overlap."""
        try:
            with get_session() as session:
                result = session.run(
                    queries.GET_SHARED_ECOSYSTEMS,
                    limit=limit,
                )
                clusters: List[EcosystemClusterItem] = []
                for record in result:
                    clusters.append(
                        EcosystemClusterItem(
                            project_a=str(record["project_a"]),
                            project_b=str(record["project_b"]),
                            domain_a=record.get("domain_a"),
                            domain_b=record.get("domain_b"),
                            shared_technologies=list(record.get("shared_techs") or []),
                            overlap_count=int(record.get("shared_count") or 0),
                            jaccard_similarity=float(record.get("jaccard_similarity") or 0.0),
                        )
                    )

                return EcosystemResponse(
                    total_pairs=len(clusters),
                    clusters=clusters,
                )
        except DatabaseUnavailableError:
            raise
        except Exception as e:
            logger.error(f"Error computing ecosystem clusters: {e}")
            raise DatabaseQueryError(f"Failed to compute ecosystems: {str(e)}")

    @staticmethod
    def get_blast_radius(tech_name: str) -> ImpactAnalysisResponse:
        """Trace architectural blast radius and downstream dependencies for a technology."""
        try:
            with get_session() as session:
                result = session.run(
                    queries.GET_BLAST_RADIUS_IMPACT,
                    tech_name=tech_name,
                )
                record = result.single()

                if not record or not record.get("target_name"):
                    raise EntityNotFoundError(f"Technology '{tech_name}' was not found in the graph.")

                impact_items: List[ImpactItem] = []

                # Dependent technologies
                for item in record.get("dependent_techs") or []:
                    if item.get("name"):
                        impact_items.append(
                            ImpactItem(
                                id=str(item["id"]),
                                name=str(item["name"]),
                                label=str(item.get("label") or "Technology"),
                                relationship=str(item["relationship"]),
                                hop_level=int(item["hop_level"]),
                                severity=str(item["severity"]),
                                context=item.get("context"),
                            )
                        )

                # Affected projects
                for item in record.get("affected_projects") or []:
                    if item.get("name"):
                        impact_items.append(
                            ImpactItem(
                                id=str(item["id"]),
                                name=str(item["name"]),
                                label=str(item.get("label") or "Project"),
                                relationship=str(item["relationship"]),
                                hop_level=int(item["hop_level"]),
                                severity=str(item["severity"]),
                                context=item.get("context"),
                            )
                        )

                # Required skills
                for item in record.get("affected_skills") or []:
                    if item.get("name"):
                        impact_items.append(
                            ImpactItem(
                                id=str(item["id"]),
                                name=str(item["name"]),
                                label=str(item.get("label") or "Skill"),
                                relationship=str(item["relationship"]),
                                hop_level=int(item["hop_level"]),
                                severity=str(item["severity"]),
                                context=item.get("context"),
                            )
                        )

                # Affected roles
                for item in record.get("affected_roles") or []:
                    if item.get("name"):
                        impact_items.append(
                            ImpactItem(
                                id=str(item["id"]),
                                name=str(item["name"]),
                                label=str(item.get("label") or "Role"),
                                relationship=str(item["relationship"]),
                                hop_level=int(item["hop_level"]),
                                severity=str(item["severity"]),
                                context=item.get("context"),
                            )
                        )

                proj_items = [i.name for i in impact_items if i.label == "Project"]
                proj_count = len(proj_items)
                skill_count = sum(1 for i in impact_items if i.label == "Skill")
                role_count = sum(1 for i in impact_items if i.label == "Role")
                tech_count = sum(1 for i in impact_items if i.label not in ("Project", "Skill", "Role"))

                proj_suffix = f" (including {', '.join(proj_items[:2])})" if proj_items else ""
                summary = (
                    f"Modifying or deprecating '{tech_name}' directly impacts {proj_count} active projects{proj_suffix}, "
                    f"{tech_count} dependent libraries/tools, {skill_count} engineering skills, and {role_count} job roles."
                )

                return ImpactAnalysisResponse(
                    target_entity=tech_name,
                    target_label=str(record.get("target_label") or "Technology"),
                    total_affected_projects=proj_count,
                    total_affected_skills=skill_count,
                    total_affected_roles=role_count,
                    total_affected_technologies=tech_count,
                    impacts=impact_items,
                    summary=summary,
                )
        except (DatabaseUnavailableError, EntityNotFoundError):
            raise
        except Exception as e:
            logger.error(f"Error computing blast radius for '{tech_name}': {e}")
            raise DatabaseQueryError(f"Failed to compute blast radius: {str(e)}")

    @staticmethod
    def get_stats() -> StatsResponse:
        """Fetch global graph database statistics, counts, and degree centrality hubs."""
        try:
            with get_session() as session:
                # Count nodes by primary label
                node_res = session.run("""
                    MATCH (n)
                    RETURN head(labels(n)) AS label, count(n) AS count
                """)
                node_counts: Dict[str, int] = {}
                total_nodes = 0
                for rec in node_res:
                    lbl = rec["label"] or "Unknown"
                    cnt = int(rec["count"])
                    node_counts[lbl] = cnt
                    total_nodes += cnt

                # Count relationships by type
                rel_res = session.run("""
                    MATCH ()-[r]->()
                    RETURN type(r) AS rel_type, count(r) AS count
                """)
                rel_counts: Dict[str, int] = {}
                total_rels = 0
                for rec in rel_res:
                    rt = rec["rel_type"] or "RELATED_TO"
                    cnt = int(rec["count"])
                    rel_counts[rt] = cnt
                    total_rels += cnt

                # Top degree hubs
                hub_res = session.run("""
                    MATCH (n)
                    OPTIONAL MATCH (n)-[r]-()
                    WITH n, head(labels(n)) AS label, count(r) AS degree
                    ORDER BY degree DESC
                    LIMIT 8
                    RETURN n.name AS name, label, n.category AS category, degree
                """)
                top_hubs: List[HubItem] = []
                for rec in hub_res:
                    top_hubs.append(
                        HubItem(
                            name=str(rec["name"]),
                            label=str(rec["label"] or "Entity"),
                            category=rec.get("category"),
                            connections_count=int(rec["degree"]),
                        )
                    )

                # Graph density calculation: 2 * |E| / (|V| * (|V| - 1))
                density = 0.0
                if total_nodes > 1:
                    density = round((2.0 * total_rels) / (total_nodes * (total_nodes - 1)), 4)

                return StatsResponse(
                    total_nodes=total_nodes,
                    total_relationships=total_rels,
                    node_counts=node_counts,
                    relationship_counts=rel_counts,
                    top_hubs=top_hubs,
                    graph_density_estimate=density,
                )
        except DatabaseUnavailableError:
            raise
        except Exception as e:
            logger.error(f"Error fetching stats from CognoDB: {e}")
            raise DatabaseQueryError(f"Failed to fetch stats: {str(e)}")

    @staticmethod
    def get_showcase_queries() -> List[CypherQueryShowcaseItem]:
        """Return the catalog of 10 core Cypher queries with documentation and SQL comparison."""
        return [
            CypherQueryShowcaseItem(
                id="search",
                title="1. Multi-Entity Parameterized Search",
                category="Search & Filter",
                cypher=queries.SEARCH_ENTITIES.strip(),
                params_example={"query": "Python", "labelFilter": "", "limit": 10},
                explanation="Fuzzy, case-insensitive multi-label search across all entity categories with dynamic relevance scoring.",
                why_relational_awkward="In relational SQL, searching across 6 different entity tables requires 6 separate SELECTs with UNION ALL and complex string pattern matching.",
                multihop_depth="1 hop",
            ),
            CypherQueryShowcaseItem(
                id="ego_network",
                title="2. Direct Ego Network (1-Hop Neighborhood)",
                category="Topology",
                cypher=queries.GET_EGO_NETWORK.strip(),
                params_example={"entity_name": "FastAPI", "entity_id": "FastAPI"},
                explanation="Extracts the complete 360-degree local topology (inbound, outbound, typed edges) around any node.",
                why_relational_awkward="In SQL, fetching all polymorphic relationships requires joining through 8 different foreign-key / junction tables simultaneously.",
                multihop_depth="1 hop",
            ),
            CypherQueryShowcaseItem(
                id="co_occurrence",
                title="3. Multi-Hop Tech Co-Occurrence (2 Hops)",
                category="Multi-Hop Traversal",
                cypher=queries.GET_TECH_CO_OCCURRENCE.strip(),
                params_example={"tech_name": "FastAPI", "limit": 8},
                explanation="Finds technologies frequently paired in production systems by traversing Tech -> Project -> Tech in a single step.",
                why_relational_awkward="Requires multiple joins on project_technology junction tables, GROUP BY, and self-joins that degrade quadratically as project records increase.",
                multihop_depth="2 hops",
            ),
            CypherQueryShowcaseItem(
                id="recommendations",
                title="4. Explainable Collaborative Graph Recommendations",
                category="Graph Recommendations",
                cypher=queries.GET_EXPLAINABLE_RECOMMENDATIONS.strip(),
                params_example={"tech_name": "PyTorch", "limit": 5},
                explanation="Multi-path affinity score weighting shared projects (3.5x), shared domains (2.0x), shared skills (1.5x), and direct graph distance.",
                why_relational_awkward="Combines heterogeneous graph signals across 4 distinct entity layers. In SQL, this requires 5 CTEs, multiple Cartesian joins, and complex NULL coalesce logic.",
                multihop_depth="2-3 hops",
            ),
            CypherQueryShowcaseItem(
                id="shortest_path",
                title="5. Shortest Path & Relationship Discovery",
                category="Path Discovery",
                cypher=queries.GET_SHORTEST_PATH.strip(),
                params_example={"source_name": "PyTorch", "target_name": "FastAPI"},
                explanation="Discovers the exact path connecting any two arbitrary entities across variable relationship types and depths.",
                why_relational_awkward="Relational SQL cannot express shortest-path traversals natively. Doing this in SQL requires recursive CTEs with cycle detection, which are notoriously slow and memory-intensive.",
                multihop_depth="Variable (*..6)",
            ),
            CypherQueryShowcaseItem(
                id="domain_bridges",
                title="6. Cross-Domain Bridge Detection",
                category="Graph Analytics",
                cypher=queries.GET_DOMAIN_BRIDGES.strip(),
                params_example={"domain_a": "Artificial Intelligence", "domain_b": "Cloud & DevOps", "limit": 6},
                explanation="Identifies technologies that bridge two distinct technical domains through shared project implementations.",
                why_relational_awkward="Requires joining Domain -> Project -> Tech <- Project <- Domain across 5 tables with dual domain filters and aggregation.",
                multihop_depth="4 hops",
            ),
            CypherQueryShowcaseItem(
                id="shared_ecosystems",
                title="7. Shared Ecosystems & Stack Similarity",
                category="Ecosystem Analysis",
                cypher=queries.GET_SHARED_ECOSYSTEMS.strip(),
                params_example={"limit": 10},
                explanation="Calculates Jaccard similarity between project tech stacks by computing graph intersection over union.",
                why_relational_awkward="Computing pairwise Jaccard set similarity across all projects in SQL requires full cross-joins with set aggregation that explode at scale.",
                multihop_depth="2 hops",
            ),
            CypherQueryShowcaseItem(
                id="blast_radius",
                title="8. Architectural Blast Radius & Impact Analysis",
                category="Impact Analysis",
                cypher=queries.GET_BLAST_RADIUS_IMPACT.strip(),
                params_example={"tech_name": "Kafka"},
                explanation="Traces downstream dependency ripple effect: dependent libraries, production projects, engineering skills, and hiring roles.",
                why_relational_awkward="Requires traversing 4 distinct hierarchy directions (dependencies, projects, skills, roles). In SQL, this requires 4 separate queries or a large, fragile UNION join.",
                multihop_depth="1-2 hops",
            ),
            CypherQueryShowcaseItem(
                id="graph_stats",
                title="9. Global Graph Statistics & Degree Centrality",
                category="Topology & Metrics",
                cypher=queries.GET_GRAPH_STATS.strip(),
                params_example={},
                explanation="Aggregates node counts by label, edge counts by type, and calculates top degree centrality hubs across the graph.",
                why_relational_awkward="Requires querying information_schema, all individual tables, and all foreign-key tables separately, followed by manual collation.",
                multihop_depth="Global",
            ),
            CypherQueryShowcaseItem(
                id="relational_awkward",
                title="10. Arbitrary Variable-Length Path Exploration",
                category="Relationally Awkward Query",
                cypher=queries.RELATIONALLY_AWKWARD_QUERY.strip(),
                params_example={"source_tech": "React", "target_tech": "PostgreSQL", "limit": 5},
                explanation="Variable-length path discovery `(start)-[*1..4]-(target)` across heterogeneous edge types (USES, DEPENDS_ON, BUILT_WITH).",
                why_relational_awkward="In relational databases, variable-length path matching with arbitrary intermediate entity types requires complex recursive Common Table Expressions (WITH RECURSIVE) with manual array tracking for loop prevention, leading to exponential join costs.",
                multihop_depth="1..4 hops (Variable)",
            ),
        ]
