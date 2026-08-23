// ==============================================================================
// TechGraph — openCypher Query Catalog & Relational Comparison
// Author: TechGraph / Wexa AI Take-Home Submission
// ==============================================================================

// ------------------------------------------------------------------------------
// Query 1: Multi-Entity Parameterized Search
// Description: Multi-label search with fuzzy matching and dynamic ranking.
// Why awkward in SQL: In SQL, searching across 6 entity tables (technologies,
// projects, domains, skills, roles, companies) requires 6 separate SELECTs
// joined with UNION ALL and slow ILIKE filters.
// ------------------------------------------------------------------------------
MATCH (n)
WHERE (n:Technology OR n:Language OR n:Framework OR n:Library OR n:Project OR n:Domain OR n:Skill OR n:Role OR n:Company)
  AND (
    toLower(n.name) CONTAINS toLower($query)
    OR toLower(coalesce(n.description, '')) CONTAINS toLower($query)
    OR toLower(coalesce(n.category, '')) CONTAINS toLower($query)
  )
  AND ($labelFilter IS NULL OR $labelFilter = '' OR any(lbl in labels(n) WHERE toLower(lbl) = toLower($labelFilter)))
OPTIONAL MATCH (n)-[r]-()
WITH n, labels(n) AS lbls, count(r) AS degree,
     CASE 
       WHEN toLower(n.name) = toLower($query) THEN 10.0
       WHEN toLower(n.name) STARTS WITH toLower($query) THEN 5.0
       ELSE 1.0
     END AS match_score
RETURN 
  coalesce(n.id, n.name) AS id,
  n.name AS name,
  head(lbls) AS primary_label,
  lbls AS labels,
  n.category AS category,
  n.description AS description,
  properties(n) AS properties,
  degree,
  match_score
ORDER BY match_score DESC, degree DESC, n.name ASC
LIMIT $limit;


// ------------------------------------------------------------------------------
// Query 2: Direct Ego Network (1-Hop Neighborhood)
// Description: Returns all direct incoming and outgoing typed relationships.
// Why awkward in SQL: In SQL, fetching all polymorphic relationships requires
// joining across 8 different foreign-key junction tables simultaneously.
// ------------------------------------------------------------------------------
MATCH (center)
WHERE (center.id = $entity_id OR center.name = $entity_name)
OPTIONAL MATCH (center)-[r]-(neighbor)
RETURN 
  coalesce(center.id, center.name) AS center_id,
  center.name AS center_name,
  labels(center) AS center_labels,
  properties(center) AS center_props,
  coalesce(neighbor.id, neighbor.name) AS neighbor_id,
  neighbor.name AS neighbor_name,
  labels(neighbor) AS neighbor_labels,
  properties(neighbor) AS neighbor_props,
  type(r) AS rel_type,
  startNode(r) = center AS is_outbound,
  properties(r) AS rel_props
LIMIT 100;


// ------------------------------------------------------------------------------
// Query 3: Multi-Hop Traversal (Tech -> Project -> Tech)
// Description: Multi-hop traversal to discover co-occurring technologies.
// Why awkward in SQL: Requires joining project_technologies on itself (self-join)
// with duplicate filtering, GROUP BY, and aggregations that degrade at scale.
// ------------------------------------------------------------------------------
MATCH (t1:Technology {name: $tech_name})<-[r1:USES]-(p:Project)-[r2:USES]->(t2:Technology)
WHERE t1 <> t2
WITH t2, count(DISTINCT p) AS shared_project_count, collect(DISTINCT p.name) AS projects
RETURN 
  t2.name AS related_tech,
  head(labels(t2)) AS primary_label,
  t2.category AS category,
  t2.description AS description,
  shared_project_count,
  projects[0..5] AS sample_projects
ORDER BY shared_project_count DESC, t2.name ASC
LIMIT $limit;


// ------------------------------------------------------------------------------
// Query 4: Graph-Native Explainable Recommendations
// Description: Multi-signal affinity weighting shared projects, domains,
// skills, and graph distance into a transparent score.
// Why awkward in SQL: Requires 4 complex CTEs, multiple Cartesian joins, and
// complex COALESCE scoring logic.
// ------------------------------------------------------------------------------
MATCH (target:Technology {name: $tech_name})
OPTIONAL MATCH (target)<-[:USES]-(p:Project)-[:USES]->(rec:Technology)
WHERE target <> rec
WITH target, rec, count(DISTINCT p) AS project_co_occurrences, collect(DISTINCT p.name) AS shared_projects

OPTIONAL MATCH (target)-[:BELONGS_TO]->(d:Domain)<-[:BELONGS_TO]-(rec)
WITH target, rec, project_co_occurrences, shared_projects, count(DISTINCT d) AS shared_domains, collect(DISTINCT d.name) AS domain_names

OPTIONAL MATCH (target)-[:REQUIRES_SKILL]->(s:Skill)<-[:REQUIRES_SKILL]-(rec)
WITH target, rec, project_co_occurrences, shared_projects, shared_domains, domain_names, count(DISTINCT s) AS shared_skills_count, collect(DISTINCT s.name) AS shared_skills

OPTIONAL MATCH (target)-[:DEPENDS_ON|RELATED_TO*1..2]-(rec)
WITH target, rec, project_co_occurrences, shared_projects, shared_domains, domain_names, shared_skills_count, shared_skills, count(*) AS direct_graph_closeness

WHERE rec IS NOT NULL
WITH rec,
     shared_projects,
     shared_skills,
     domain_names,
     (project_co_occurrences * 3.5 + shared_domains * 2.0 + shared_skills_count * 1.5 + (CASE WHEN direct_graph_closeness > 0 THEN 2.5 ELSE 0 END)) AS total_score
WHERE total_score > 0
RETURN 
  rec.name AS name,
  head(labels(rec)) AS label,
  rec.category AS category,
  rec.description AS description,
  total_score AS score,
  shared_projects[0..3] AS shared_projects,
  shared_skills[0..3] AS shared_skills,
  domain_names[0..2] AS shared_domains
ORDER BY score DESC
LIMIT $limit;


// ------------------------------------------------------------------------------
// Query 5: Shortest Path & Relationship Discovery
// Description: Discovers shortest relationship chain between any two entities.
// Why awkward in SQL: Relational databases cannot compute shortest paths natively.
// In SQL this requires recursive CTEs with array accumulation and cycle prevention.
// ------------------------------------------------------------------------------
MATCH (source {name: $source_name}), (target {name: $target_name})
MATCH p = shortestPath((source)-[*..6]-(target))
RETURN 
  length(p) AS path_length,
  [n IN nodes(p) | {
    id: coalesce(n.id, n.name),
    name: n.name,
    label: head(labels(n)),
    labels: labels(n),
    category: n.category,
    description: n.description,
    properties: properties(n)
  }] AS nodes,
  [r IN relationships(p) | {
    id: toString(id(r)),
    source: coalesce(startNode(r).id, startNode(r).name),
    target: coalesce(endNode(r).id, endNode(r).name),
    type: type(r),
    properties: properties(r)
  }] AS edges;


// ------------------------------------------------------------------------------
// Query 6: Domain Bridge Detection
// Description: Identifies technologies that bridge two distinct technical domains.
// Why awkward in SQL: Joining across 5 tables with dual domain filters and
// multiplying aggregations causes huge intermediate join sizes.
// ------------------------------------------------------------------------------
MATCH (d1:Domain {name: $domain_a})<-[:BELONGS_TO]-(p1:Project)-[:USES]->(tech:Technology)<-[:USES]-(p2:Project)-[:BELONGS_TO]->(d2:Domain {name: $domain_b})
WHERE d1 <> d2 AND p1 <> p2
WITH tech, count(DISTINCT p1) AS p1_count, count(DISTINCT p2) AS p2_count,
     collect(DISTINCT p1.name) AS p1_names, collect(DISTINCT p2.name) AS p2_names
RETURN 
  tech.name AS name,
  tech.category AS category,
  tech.description AS description,
  $domain_a AS domain_a,
  $domain_b AS domain_b,
  p1_count AS relevance_a,
  p2_count AS relevance_b,
  (p1_count * p2_count) AS bridge_score,
  (p1_names[0..2] + p2_names[0..2]) AS connecting_projects
ORDER BY bridge_score DESC, tech.name ASC
LIMIT $limit;


// ------------------------------------------------------------------------------
// Query 7: Shared Ecosystems & Stack Similarity
// Description: Finds project pairs sharing multiple technologies & Jaccard overlap.
// Why awkward in SQL: Calculating pairwise Jaccard set similarity across all projects
// requires full quadratic Cartesian joins that are prohibitively slow in SQL.
// ------------------------------------------------------------------------------
MATCH (p1:Project)-[:USES]->(t:Technology)<-[:USES]-(p2:Project)
WHERE id(p1) < id(p2)
OPTIONAL MATCH (p1)-[:BELONGS_TO]->(d1:Domain)
OPTIONAL MATCH (p2)-[:BELONGS_TO]->(d2:Domain)
WITH p1, p2, head(collect(d1.name)) AS dom1, head(collect(d2.name)) AS dom2,
     collect(DISTINCT t.name) AS shared_techs, count(DISTINCT t) AS shared_count
WHERE shared_count >= 2
MATCH (p1)-[:USES]->(t_all_1:Technology)
WITH p1, p2, dom1, dom2, shared_techs, shared_count, count(DISTINCT t_all_1) AS total_1
MATCH (p2)-[:USES]->(t_all_2:Technology)
WITH p1, p2, dom1, dom2, shared_techs, shared_count, total_1, count(DISTINCT t_all_2) AS total_2
WITH p1.name AS project_a, p2.name AS project_b, dom1 AS domain_a, dom2 AS domain_b,
     shared_techs, shared_count,
     round(toFloat(shared_count) / toFloat(total_1 + total_2 - shared_count) * 100.0) / 100.0 AS jaccard_similarity
RETURN project_a, project_b, domain_a, domain_b, shared_techs, shared_count, jaccard_similarity
ORDER BY shared_count DESC, jaccard_similarity DESC
LIMIT $limit;


// ------------------------------------------------------------------------------
// Query 8: Architectural Blast Radius & Impact Analysis
// Description: Traces downstream ripple effects across libraries, projects, skills, roles.
// Why awkward in SQL: Requires traversing 4 distinct hierarchy branches simultaneously.
// In SQL, this requires 4 separate queries or a large UNION join with empty columns.
// ------------------------------------------------------------------------------
MATCH (target)
WHERE target.name = $tech_name OR target.id = $tech_name
OPTIONAL MATCH (target)<-[r_dep:DEPENDS_ON]-(dep_tech:Technology)
OPTIONAL MATCH (target)<-[r_use:USES]-(proj:Project)
OPTIONAL MATCH (target)-[r_skill:REQUIRES_SKILL]->(skill:Skill)
OPTIONAL MATCH (skill)<-[r_role:REQUIRES]-(role:Role)
RETURN 
  target.name AS target_name,
  head(labels(target)) AS target_label,
  collect(DISTINCT {
    id: coalesce(dep_tech.id, dep_tech.name),
    name: dep_tech.name,
    label: head(labels(dep_tech)),
    relationship: 'DEPENDS_ON',
    hop_level: 1,
    severity: 'critical'
  }) AS dependent_techs,
  collect(DISTINCT {
    id: coalesce(proj.id, proj.name),
    name: proj.name,
    label: 'Project',
    relationship: 'USES',
    hop_level: 1,
    severity: 'high'
  }) AS affected_projects,
  collect(DISTINCT {
    id: coalesce(skill.id, skill.name),
    name: skill.name,
    label: 'Skill',
    relationship: 'REQUIRES_SKILL',
    hop_level: 1,
    severity: 'medium'
  }) AS affected_skills,
  collect(DISTINCT {
    id: coalesce(role.id, role.name),
    name: role.name,
    label: 'Role',
    relationship: 'REQUIRES',
    hop_level: 2,
    severity: 'low'
  }) AS affected_roles;


// ------------------------------------------------------------------------------
// Query 9: Global Graph Statistics & Degree Centrality
// Description: Aggregates node counts, relationship counts, and top hubs.
// Why awkward in SQL: Requires querying multiple distinct tables, metadata schemas,
// and foreign-key tables with separate count queries.
// ------------------------------------------------------------------------------
CALL {
  MATCH (n)
  RETURN labels(n) AS lbls, count(n) AS cnt
}
WITH collect({labels: lbls, count: cnt}) AS node_stats
CALL {
  MATCH ()-[r]->()
  RETURN type(r) AS rel_type, count(r) AS cnt
}
WITH node_stats, collect({type: rel_type, count: cnt}) AS rel_stats
MATCH (h)
OPTIONAL MATCH (h)-[r]-()
WITH node_stats, rel_stats, h, count(r) AS degree
ORDER BY degree DESC
LIMIT 10
RETURN 
  node_stats,
  rel_stats,
  collect({
    name: h.name,
    label: head(labels(h)),
    category: h.category,
    degree: degree
  }) AS top_hubs;


// ------------------------------------------------------------------------------
// Query 10: Relationally Awkward Variable-Length Multi-Hop Query
// Description: Traverses paths between two technologies within 1..4 hops.
// Why awkward in SQL: In SQL, variable-length path matching with arbitrary
// intermediate entity types requires complex recursive Common Table Expressions
// (WITH RECURSIVE) with manual array tracking for loop prevention, leading to
// exponential join costs.
// ------------------------------------------------------------------------------
MATCH path = (start:Technology {name: $source_tech})-[*1..4]-(target:Technology {name: $target_tech})
WHERE all(rel IN relationships(path) WHERE type(rel) IN ['USES', 'DEPENDS_ON', 'BUILT_WITH', 'RELATED_TO'])
RETURN 
  length(path) AS hop_depth,
  [n IN nodes(path) | n.name + ' (' + head(labels(n)) + ')'] AS transit_nodes,
  [r IN relationships(path) | type(r)] AS relationship_chain
ORDER BY hop_depth ASC
LIMIT $limit;
