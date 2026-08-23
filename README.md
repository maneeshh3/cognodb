# TechGraph — Technology & Project Relationship Explorer

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![CognoDB](https://img.shields.io/badge/Database-CognoDB%20(openCypher)-06B6D4.svg)](https://cognodb.com)
[![Neo4j Driver](https://img.shields.io/badge/Driver-Official%20Neo4j%20Python%205.x-008CC1.svg?logo=neo4j&logoColor=white)](https://neo4j.com/docs/python-manual/current/)
[![Vercel](https://img.shields.io/badge/Deploy-Vercel%20Serverless-black.svg?logo=vercel&logoColor=white)](https://vercel.com)
[![Tests](https://img.shields.io/badge/Tests-12%20Passed%20(pytest)-10B981.svg)](https://docs.pytest.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Submission for the Wexa AI Take-Home Assignment: "Build a Graph Database Application"**  
> *Author: Autonomous Senior Full-Stack Engineer*

---

## 🌟 Overview

Modern software engineering ecosystems are inherently relational, interconnected, and heterogeneous. An enterprise architecture is never a collection of isolated tables: a single language (e.g., Python) powers frameworks (e.g., FastAPI, PyTorch), which in turn form the backbone of complex multi-agent AI systems (e.g., OpenAGI Agent Fleet), deployed across cloud providers (AWS, GCP), requiring specialized developer competencies (Vector Similarity Search, Async Concurrency), and defining critical hiring roles (AI/ML Platform Engineer).

**TechGraph** is a full-stack, graph-native intelligence platform and interactive relationship explorer built with **FastAPI**, **CognoDB (openCypher over Bolt Protocol using the official Neo4j Python Driver)**, and an interactive modern web frontend.

TechGraph solves real-world developer ecosystem challenges that are computationally awkward or prohibitive in relational databases: multi-hop dependency tracing, explainable collaborative graph recommendations, shortest-path connection discovery, domain bridge detection, and architectural blast radius analysis.

---

## 💡 Why a Graph Database? (Relational vs. Graph Comparison)

In a relational database (SQL), relationships are represented implicitly via foreign keys and junction tables. As query depth increases or requires traversing heterogeneous entity types, relational systems suffer from exponential join degradation, complex recursive Common Table Expressions (CTEs), and query brittleness.

In contrast, **CognoDB** treats relationships as first-class citizens using index-free adjacency and property graph traversal:

| Problem Domain | Relational Database (SQL) Challenge | Graph Database (CognoDB / openCypher) Advantage |
| :--- | :--- | :--- |
| **Multi-Hop Co-Occurrence** *(Tech A → Project → Tech B)* | Requires joining 3+ tables (`technologies`, `project_technologies`, `projects`) with a quadratic self-join, duplicate filtering, and aggregation. | Single natural traversal: `(t1)<-[:USES]-(p:Project)-[:USES]->(t2)`. Executed in linear time. |
| **Shortest Path & Discovery** *(A → ? → ? → B)* | Relational SQL cannot express shortest path natively. Requires complex `WITH RECURSIVE` CTEs with cycle tracking that frequently crash or time out. | Native shortest path function: `shortestPath((a)-[*..6]-(b))`. |
| **Explainable Recommendations** | Requires 4 separate CTEs joining across skills, projects, domains, and frameworks with cumbersome Cartesian cross-products. | Multi-pattern graph traversal weighting project co-use, shared domains, and skill chains in a single query. |
| **Architectural Blast Radius** *(Deprecation Ripple Effect)* | Requires querying 4 distinct hierarchical tables (projects, downstream tools, skills, roles) with separate queries or complex UNIONs. | Multi-directional graph traversal matching inbound `[:DEPENDS_ON]`, `[:USES]`, and outbound `[:REQUIRES_SKILL]` in one query. |
| **Cross-Domain Bridge Detection** | Joining `Domain A` → `Project` → `Tech` ← `Project` ← `Domain B` creates massive intermediate join tables in SQL. | Pattern matching isolates bridge nodes directly through graph intersections. |

---

## 🚀 Key Features

* **Interactive Network Canvas**: Hardware-accelerated graph visualization powered by Vis-Network with physics stabilization, node clustering, zoom/pan controls, and click-to-inspect drawers.
* **Multi-Hop Path Finder**: Discovers the shortest connection chain between any two arbitrary technologies, frameworks, or projects, providing step-by-step visual node traces and natural-language explanations.
* **Explainable Graph Recommendations**: Collaborative filtering engine that produces ranked recommendations with transparent graph reasoning trails (e.g., `PyTorch` → used in `OpenAGI Agent Fleet` → uses `FastAPI` & `CUDA`).
* **Architectural Blast Radius & Impact Analyzer**: Quantifies the downstream ripple effect when a technology or database is deprecated or modified, surfacing affected projects (High Severity), dependent libraries (Critical), required skills, and job roles.
* **Cross-Domain Bridge Finder**: Discovers technologies that facilitate cross-domain architectures (e.g., bridging *Artificial Intelligence* and *Cloud & DevOps*).
* **Shared Ecosystem Overlaps**: Computes pairwise Jaccard similarity between project tech stacks using graph set intersections.
* **Interactive Cypher Lab & SQL Diff**: Live playground showcasing all 10 core openCypher queries with live execution against CognoDB, latency benchmarking, and SQL comparisons.
* **Graceful Degraded Mode**: Real-time heartbeat health monitor; if CognoDB is temporarily unreachable, the frontend gracefully informs the user without crashing.
* **100% Parameterized Cypher**: Zero string concatenation in query execution, preventing Cypher injection and enabling query plan caching.
* **Vercel Serverless Ready**: Architected for single-command deployment to Vercel without persistent VM requirements.

---

## 🏗 Architecture

```mermaid
graph TD
    User["Web Browser Client (SPA, Vis-Network, Lucide Icons)"]
    Vercel["Vercel Edge / Serverless Platform"]
    API["FastAPI App (app.main / api.index)"]
    Service["GraphService Layer (app.services.graph_service)"]
    Driver["Official Neo4j Python Driver 5.x (Connection Pool Singleton)"]
    CognoDB[("CognoDB Graph Instance (bolt+s://db-1b881e0f.bravo.databases.cognodb.com)")]

    User -->|HTTP / REST API| Vercel
    Vercel --> API
    API --> Service
    Service -->|Parameterized openCypher| Driver
    Driver -->|Bolt+s Protocol (Encrypted)| CognoDB
```

---

## 📊 Graph Data Model

The TechGraph domain model captures real-world engineering relationships across 6 distinct labeled node types and 8 typed relationships:

```mermaid
graph LR
    Tech["Technology / Language / Framework / Library"]
    Proj["Project"]
    Dom["Domain"]
    Skill["Skill"]
    Role["Role"]
    Comp["Company"]

    Tech -->|DEPENDS_ON| Tech
    Tech -->|RELATED_TO| Tech
    Tech -->|SIMILAR_TO| Tech
    Proj -->|USES| Tech
    Proj -->|BUILT_WITH| Tech
    Proj -->|BELONGS_TO| Dom
    Proj -->|DEVELOPED_BY| Comp
    Tech -->|BELONGS_TO| Dom
    Tech -->|REQUIRES_SKILL| Skill
    Role -->|REQUIRES| Skill
    Comp -->|USES| Tech
```

### Node Labels & Schema
1. `Technology` (`:Technology`, `:Language`, `:Framework`, `:Library`, `:Database`, `:Tool`, `:Infrastructure`): `name`, `category`, `description`
2. `Project`: `name`, `category`, `description`
3. `Domain`: `name`, `category`, `description`
4. `Skill`: `name`, `category`, `description`
5. `Role`: `name`, `category`, `description`
6. `Company`: `name`, `category`, `description`

### Typed Relationships & Properties
* `(:Technology)-[:DEPENDS_ON {type: 'runtime'|'dev', weight: float}]->(:Technology)`
* `(:Technology)-[:RELATED_TO {strength: float, context: string}]->(:Technology)`
* `(:Technology)-[:SIMILAR_TO {alternative_to: boolean, reason: string}]->(:Technology)`
* `(:Project)-[:USES {layer: 'frontend'|'backend'|'database'|'infra', critical: boolean}]->(:Technology)`
* `(:Project)-[:BELONGS_TO]->(:Domain)`
* `(:Project)-[:DEVELOPED_BY]->(:Company)`
* `(:Technology)-[:BELONGS_TO]->(:Domain)`
* `(:Technology)-[:REQUIRES_SKILL {proficiency: 'intermediate'|'advanced'}]->(:Skill)`
* `(:Role)-[:REQUIRES {importance: 'core'|'secondary'}]->(:Skill)`

---

## 🔍 Core Cypher Queries

### 1. Multi-Hop Traversal (2-Hop Co-Occurrence)
Traverses `Technology A <-[:USES]- Project -[:USES]-> Technology B` to find technologies frequently paired in production systems:
```cypher
MATCH (t1:Technology {name: $tech_name})<-[r1:USES]-(p:Project)-[r2:USES]->(t2:Technology)
WHERE t1 <> t2
WITH t2, count(DISTINCT p) AS shared_project_count, collect(DISTINCT p.name) AS projects
RETURN 
  t2.name AS related_tech,
  head(labels(t2)) AS primary_label,
  t2.category AS category,
  shared_project_count,
  projects[0..5] AS sample_projects
ORDER BY shared_project_count DESC
LIMIT $limit;
```

### 2. Shortest Path & Relationship Discovery
Discovers the exact shortest relationship chain connecting two arbitrary entities:
```cypher
MATCH (source {name: $source_name}), (target {name: $target_name})
MATCH p = shortestPath((source)-[*..6]-(target))
RETURN 
  length(p) AS path_length,
  [n IN nodes(p) | {id: coalesce(n.id, n.name), name: n.name, label: head(labels(n))}] AS nodes,
  [r IN relationships(p) | {source: startNode(r).name, target: endNode(r).name, type: type(r)}] AS edges;
```

### 3. Explainable Collaborative Graph Recommendations
Calculates a multi-path affinity score weighting shared projects (3.5x), shared domains (2.0x), and shared skills (1.5x):
```cypher
MATCH (target:Technology {name: $tech_name})
OPTIONAL MATCH (target)<-[:USES]-(p:Project)-[:USES]->(rec:Technology)
WHERE target <> rec
WITH target, rec, count(DISTINCT p) AS project_co_occurrences, collect(DISTINCT p.name) AS shared_projects

OPTIONAL MATCH (target)-[:BELONGS_TO]->(d:Domain)<-[:BELONGS_TO]-(rec)
WITH target, rec, project_co_occurrences, shared_projects, count(DISTINCT d) AS shared_domains, collect(DISTINCT d.name) AS domain_names

OPTIONAL MATCH (target)-[:REQUIRES_SKILL]->(s:Skill)<-[:REQUIRES_SKILL]-(rec)
WITH target, rec, project_co_occurrences, shared_projects, shared_domains, domain_names, count(DISTINCT s) AS shared_skills_count, collect(DISTINCT s.name) AS shared_skills

WHERE rec IS NOT NULL
WITH rec, shared_projects, shared_skills, domain_names,
     (project_co_occurrences * 3.5 + shared_domains * 2.0 + shared_skills_count * 1.5) AS total_score
WHERE total_score > 0
RETURN rec.name AS name, head(labels(rec)) AS label, total_score AS score, shared_projects, shared_skills
ORDER BY score DESC
LIMIT $limit;
```

### 4. Cross-Domain Bridge Detection
Discovers technologies that bridge two distinct technical domains through shared project implementations:
```cypher
MATCH (d1:Domain {name: $domain_a})<-[:BELONGS_TO]-(p1:Project)-[:USES]->(tech:Technology)<-[:USES]-(p2:Project)-[:BELONGS_TO]->(d2:Domain {name: $domain_b})
WHERE d1 <> d2 AND p1 <> p2
WITH tech, count(DISTINCT p1) AS p1_count, count(DISTINCT p2) AS p2_count,
     collect(DISTINCT p1.name) AS p1_names, collect(DISTINCT p2.name) AS p2_names
RETURN 
  tech.name AS name,
  tech.category AS category,
  $domain_a AS domain_a,
  $domain_b AS domain_b,
  (p1_count * p2_count) AS bridge_score,
  (p1_names[0..2] + p2_names[0..2]) AS connecting_projects
ORDER BY bridge_score DESC
LIMIT $limit;
```

### 5. Relationally Awkward Variable-Length Multi-Hop Query
Explores variable-length paths `(start)-[*1..4]-(target)` across heterogeneous edge types:
```cypher
MATCH path = (start:Technology {name: $source_tech})-[*1..4]-(target:Technology {name: $target_tech})
WHERE all(rel IN relationships(path) WHERE type(rel) IN ['USES', 'DEPENDS_ON', 'BUILT_WITH', 'RELATED_TO'])
RETURN 
  length(path) AS hop_depth,
  [n IN nodes(path) | n.name + ' (' + head(labels(n)) + ')'] AS transit_nodes,
  [r IN relationships(path) | type(r)] AS relationship_chain
ORDER BY hop_depth ASC
LIMIT $limit;
```
> **Why awkward in SQL?** In SQL, variable-length path matching with arbitrary intermediate entity types requires complex recursive Common Table Expressions (`WITH RECURSIVE`) with manual array tracking for loop prevention, causing severe exponential join degradation.

---

## 🛠 Tech Stack

* **Backend**: Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Pydantic-Settings
* **Database Layer**: CognoDB (openCypher over Bolt Protocol)
* **Driver**: Official `neo4j` Python Driver (5.x)
* **Frontend**: HTML5, Modern CSS (Dark Developer Design System), Vanilla JS (ES6+), Vis-Network, Lucide Icons
* **Testing**: pytest, pytest-asyncio, httpx
* **Deployment**: Vercel Serverless (`vercel.json` + `api/index.py`)

---

## 📁 Project Structure

```text
cognodb/
├── api/
│   └── index.py               # Vercel serverless entrypoint
├── app/
│   ├── __init__.py
│   ├── main.py                # FastAPI application setup & lifecycle
│   ├── config.py              # Pydantic Settings & environment manager
│   ├── exceptions.py          # Domain-specific exceptions
│   ├── db/
│   │   ├── __init__.py
│   │   ├── connection.py      # Neo4j driver connection pool singleton & health checks
│   │   └── queries.py         # 10 Parameterized openCypher queries
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py         # Pydantic data schemas & API models
│   ├── services/
│   │   ├── __init__.py
│   │   └── graph_service.py   # Business logic for graph traversals & analytics
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── health.py          # GET /api/health (with CognoDB verification)
│   │   ├── stats.py           # GET /api/stats (counts & centrality hubs)
│   │   ├── search.py          # GET /api/search, GET /api/entities/{id}
│   │   ├── graph.py           # GET /api/graph/explore
│   │   ├── path.py            # GET /api/path (shortest path discovery)
│   │   ├── recommendations.py # GET /api/recommendations/{tech}
│   │   ├── analytics.py       # GET /api/analytics/bridges, impact, ecosystems
│   │   └── cypher_lab.py      # POST /api/cypher/execute (live showcase runner)
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css      # Dark theme UI styles
│   │   ├── js/
│   │   │   ├── api.js         # API client
│   │   │   ├── graph.js       # Vis-Network graph visualization engine
│   │   │   └── app.js         # Main UI controller & tab switcher
│   │   └── favicon.svg        # TechGraph vector brand icon
│   └── templates/
│       └── index.html         # Single-page application HTML template
├── scripts/
│   └── seed.py                # Idempotent CognoDB seed script
├── queries/
│   └── examples.cypher        # Raw openCypher catalog & SQL comparisons
├── tests/
│   ├── __init__.py
│   ├── conftest.py            # Mock fixtures for offline CI/CD testing
│   ├── test_health.py         # Health check tests
│   ├── test_search.py         # Search & validation tests
│   ├── test_graph_service.py  # Graph traversal & blast radius tests
│   └── test_api_routes.py     # API endpoint & Cypher runner tests
├── .env.example               # Environment variables template
├── .gitignore                 # Git ignore rules (secrets protected)
├── requirements.txt           # Python dependencies
├── vercel.json                # Vercel serverless configuration
├── LICENSE                    # MIT License
└── README.md                  # Comprehensive documentation
```

---

## ⚡ Local Setup & Development

### 1. Clone & Setup Virtual Environment
```bash
git clone <your-repo-url>
cd cognodb

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Edit `.env` with your CognoDB credentials:
```env
COGNODB_URI=bolt+s://db-1b881e0f.bravo.databases.cognodb.com
COGNODB_USERNAME=cognodb
COGNODB_PASSWORD=your_actual_cognodb_password_here
COGNODB_DATABASE=neo4j
APP_ENV=development
LOG_LEVEL=INFO
```
> ⚠️ **Security Notice**: Never commit your real password to Git. Keep `.env` in `.gitignore`. The development password should be rotated before production deployment.

### 3. Run the CognoDB Seed Script
Populate your CognoDB instance with realistic seed data:
```bash
python scripts/seed.py
```
*To clear existing data before seeding:*
```bash
python scripts/seed.py --clear
```

### 4. Run the Automated Test Suite
```bash
pytest -v
```

### 5. Start the Local Server
```bash
uvicorn app.main:app --reload --port 8000
```
Open your browser and navigate to:
* **Web UI Dashboard**: [http://localhost:8000](http://localhost:8000)
* **Interactive API Docs (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## ☁️ Vercel Deployment

This project is pre-configured for zero-friction deployment to Vercel via `@vercel/python`.

### Option A: Deploy via Vercel CLI
```bash
# 1. Install Vercel CLI
npm install -g vercel

# 2. Deploy from project root
vercel

# 3. Set production environment variables in Vercel
vercel env add COGNODB_URI
vercel env add COGNODB_USERNAME
vercel env add COGNODB_PASSWORD
vercel env add COGNODB_DATABASE

# 4. Deploy to production
vercel --prod
```

### Option B: Deploy via Vercel GitHub Integration
1. Push this repository to GitHub.
2. In the Vercel Dashboard, click **Add New Project** and import this repository.
3. In the **Environment Variables** section, add:
   * `COGNODB_URI` = `bolt+s://db-1b881e0f.bravo.databases.cognodb.com`
   * `COGNODB_USERNAME` = `cognodb`
   * `COGNODB_PASSWORD` = `[YOUR_COGNODB_PASSWORD]`
   * `COGNODB_DATABASE` = `neo4j`
4. Click **Deploy**. Vercel will automatically build and route all traffic to `api/index.py`.

---

## 📸 Screenshots & Demos

### 1. Overview & Top Degree Centrality Hubs
Explore node and relationship counters, global degree centrality hubs, and project ecosystem pairs with Jaccard stack overlap metrics.

### 2. Interactive Graph Explorer
Inspect full 360-degree ego networks, filter by node labels (`Technology`, `Project`, `Domain`, `Skill`, `Role`), toggle physics simulations, and click to inspect properties in the slideout drawer.

### 3. Multi-Hop Path Discovery
Find connections between any two entities (e.g. `PyTorch` ➔ `FastAPI`) with step-by-step visual hop chains and automated natural-language explanations.

### 4. Architectural Blast Radius Analyzer
Assess the downstream ripple effect if a technology or library is modified or deprecated, detailing dependent libraries, production projects, required skills, and affected engineering roles.

### 5. Live Cypher Lab & SQL Diff
Interactive playground running all 10 parameterized openCypher queries directly against CognoDB with latency metrics and relational SQL comparisons.

---

## 🔒 Security Practices

* **Zero Hard-Coded Credentials**: All credentials (`COGNODB_PASSWORD`, etc.) are strictly loaded from environment variables via Pydantic Settings.
* **100% Parameterized openCypher**: Every query uses Bolt parameters (`$tech_name`, `$source_name`, `$query`), eliminating Cypher injection risks.
* **Safe Error Masking**: Internal database exceptions and connection strings are masked in API responses, ensuring credentials are never leaked.
* **Idempotent Seeding**: The seed script uses `MERGE` clauses, ensuring safe repeated executions without duplicate node generation.

---

## 📄 License

MIT License — Copyright (c) 2025 TechGraph Contributors.
