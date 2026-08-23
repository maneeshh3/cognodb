#!/usr/bin/env python3
"""
CognoDB Seed Script for TechGraph — Technology & Project Relationship Explorer.

This script idempotently populates CognoDB with a rich, realistic graph dataset
spanning Technologies, Frameworks, Libraries, Projects, Domains, Skills, Roles, and Companies.

Usage:
    python scripts/seed.py
    python scripts/seed.py --clear
"""

import argparse
import os
import sys
import time
from typing import Dict, List, Tuple
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from neo4j import GraphDatabase, exceptions as neo4j_exceptions
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

COGNODB_URI = os.getenv("COGNODB_URI", "bolt+s://db-1b881e0f.bravo.databases.cognodb.com")
COGNODB_USERNAME = os.getenv("COGNODB_USERNAME", "cognodb")
COGNODB_PASSWORD = os.getenv("COGNODB_PASSWORD", "")
COGNODB_DATABASE = os.getenv("COGNODB_DATABASE", "neo4j")


# ==============================================================================
# SEED DATA DEFINITIONS
# ==============================================================================

DOMAINS = [
    {"name": "Artificial Intelligence", "category": "AI/ML", "description": "Machine learning, neural networks, foundation models, and vector embeddings."},
    {"name": "Cloud & DevOps", "category": "Infrastructure", "description": "Container orchestration, cloud platforms, CI/CD pipelines, and infrastructure as code."},
    {"name": "Data Platform & Analytics", "category": "Data", "description": "Large-scale data processing, distributed storage, stream pipelines, and data warehouses."},
    {"name": "Web Platforms & Frontend", "category": "Frontend", "description": "Client applications, modern frameworks, rendering engines, and browser UX."},
    {"name": "Distributed Systems", "category": "Backend", "description": "High-throughput, fault-tolerant backend architectures and consensus protocols."},
    {"name": "FinTech & Payments", "category": "Industry", "description": "High-security transaction engines, ledger consistency, and payment gateways."},
    {"name": "Cybersecurity", "category": "Security", "description": "Zero trust architecture, cryptography, perimeter defense, and vulnerability scanning."},
    {"name": "Developer Tooling", "category": "DevTools", "description": "Compilers, IDEs, code analysis, CI/CD automation, and SDK ecosystems."},
    {"name": "Healthcare Tech", "category": "BioTech", "description": "Computational biology, medical graphs, HIPAA compliant data systems, and diagnostics."},
]

COMPANIES = [
    {"name": "OpenAI", "category": "AI Research", "description": "Pioneering AI research and creator of GPT and ChatGPT."},
    {"name": "Wexa AI", "category": "AI Automation", "description": "Next-generation AI agents and intelligent workflow automation platforms."},
    {"name": "Vercel", "category": "Cloud Platform", "description": "Frontend cloud platform and creators of Next.js."},
    {"name": "Stripe", "category": "Financial Tech", "description": "Global economic infrastructure and online payment processing."},
    {"name": "Databricks", "category": "Data Platform", "description": "Lakehouse platform combining data warehouses and data lakes."},
    {"name": "Cloudflare", "category": "Cloud & Security", "description": "Global edge network and web security platform."},
    {"name": "Netflix", "category": "Streaming & Media", "description": "Global entertainment streaming service and distributed systems pioneer."},
    {"name": "Uber", "category": "Mobility & Logistics", "description": "Real-time dispatch, geospatial graphs, and logistics platform."},
    {"name": "Spotify", "category": "Audio Streaming", "description": "Personalized music recommendation graphs and audio streaming."},
    {"name": "Google", "category": "Big Tech", "description": "Global search, cloud infrastructure, AI models, and Android."},
    {"name": "Anthropic", "category": "AI Safety", "description": "AI safety company and creators of Claude foundation models."},
]

# Technologies with specific sub-labels (Language, Framework, Library, Database, Tool, Infrastructure)
TECHNOLOGIES = [
    # Languages
    {"name": "Python", "labels": ["Technology", "Language"], "category": "Programming Language", "description": "High-level interpreted language standard for AI/ML, data science, and backend APIs."},
    {"name": "TypeScript", "labels": ["Technology", "Language"], "category": "Programming Language", "description": "Typed superset of JavaScript providing static types for scalable web applications."},
    {"name": "Rust", "labels": ["Technology", "Language"], "category": "Programming Language", "description": "Systems language offering memory safety without garbage collection and blazing performance."},
    {"name": "Go", "labels": ["Technology", "Language"], "category": "Programming Language", "description": "Statically typed compiled language designed for concurrency and cloud microservices."},
    {"name": "SQL", "labels": ["Technology", "Language"], "category": "Query Language", "description": "Declarative language for querying and managing relational tabular databases."},
    {"name": "C++", "labels": ["Technology", "Language"], "category": "Programming Language", "description": "High-performance systems language widely used in AI kernels, game engines, and browsers."},

    # Frameworks & Backend
    {"name": "FastAPI", "labels": ["Technology", "Framework"], "category": "Backend Framework", "description": "Modern, high-performance async Python web framework based on Pydantic and type hints."},
    {"name": "Next.js", "labels": ["Technology", "Framework"], "category": "Web Framework", "description": "React framework for production with hybrid static & server rendering and edge routes."},
    {"name": "React", "labels": ["Technology", "Library"], "category": "UI Library", "description": "Declarative component-based JavaScript library for building interactive user interfaces."},
    {"name": "Django", "labels": ["Technology", "Framework"], "category": "Backend Framework", "description": "Batteries-included Python web framework for rapid development and clean design."},
    {"name": "Node.js", "labels": ["Technology", "Infrastructure"], "category": "Runtime Environment", "description": "V8-powered asynchronous event-driven JavaScript runtime for scalable backend servers."},
    {"name": "Vue.js", "labels": ["Technology", "Framework"], "category": "UI Library", "description": "Progressive JavaScript framework for building approachable and performant web interfaces."},
    {"name": "Tailwind CSS", "labels": ["Technology", "Tool"], "category": "Styling", "description": "Utility-first CSS framework for rapid modern UI composition."},

    # Databases & Storage
    {"name": "CognoDB", "labels": ["Technology", "Database"], "category": "Graph Database", "description": "High-performance graph database speaking openCypher over Bolt for connected data."},
    {"name": "Neo4j", "labels": ["Technology", "Database"], "category": "Graph Database", "description": "Native graph database platform optimized for graph traversals and pattern matching."},
    {"name": "PostgreSQL", "labels": ["Technology", "Database"], "category": "Relational Database", "description": "Advanced open-source relational database with powerful JSONB and indexing support."},
    {"name": "Redis", "labels": ["Technology", "Database"], "category": "In-Memory Store", "description": "Ultra-fast in-memory data structure store used as database, cache, and message broker."},
    {"name": "Pinecone", "labels": ["Technology", "Database"], "category": "Vector Database", "description": "Managed cloud-native vector database designed for high-scale LLM similarity search."},
    {"name": "Qdrant", "labels": ["Technology", "Database"], "category": "Vector Database", "description": "Open-source vector similarity search engine written in Rust with payload filtering."},
    {"name": "ClickHouse", "labels": ["Technology", "Database"], "category": "OLAP Database", "description": "Column-oriented database management system for real-time analytical reporting."},

    # AI / ML & LLMs
    {"name": "PyTorch", "labels": ["Technology", "Framework"], "category": "Machine Learning", "description": "Dynamic tensor computation library with GPU acceleration and deep learning tools."},
    {"name": "TensorFlow", "labels": ["Technology", "Framework"], "category": "Machine Learning", "description": "End-to-end open source machine learning platform developed by Google."},
    {"name": "LangChain", "labels": ["Technology", "Framework"], "category": "LLM Orchestration", "description": "Framework for developing context-aware applications powered by LLMs and tools."},
    {"name": "LlamaIndex", "labels": ["Technology", "Framework"], "category": "Data Framework for LLMs", "description": "Data framework to connect custom data sources to large language models."},
    {"name": "Hugging Face Transformers", "labels": ["Technology", "Library"], "category": "NLP & Models", "description": "State-of-the-art pretrained transformer models for NLP, vision, and audio."},
    {"name": "vLLM", "labels": ["Technology", "Library"], "category": "LLM Inference", "description": "High-throughput and memory-efficient LLM serving engine using PagedAttention."},
    {"name": "CUDA", "labels": ["Technology", "Tool"], "category": "GPU Acceleration", "description": "Parallel computing platform and programming model developed by NVIDIA."},
    {"name": "scikit-learn", "labels": ["Technology", "Library"], "category": "Machine Learning", "description": "Simple and efficient tools for predictive data analysis and classical ML in Python."},

    # DevOps, Cloud & Streaming
    {"name": "Docker", "labels": ["Technology", "Tool"], "category": "Containerization", "description": "Container platform for building, sharing, and running distributed applications."},
    {"name": "Kubernetes", "labels": ["Technology", "Infrastructure"], "category": "Orchestration", "description": "Production-grade container orchestration system for automating deployment and scaling."},
    {"name": "Kafka", "labels": ["Technology", "Infrastructure"], "category": "Message Streaming", "description": "Distributed event streaming platform for high-performance data pipelines and streaming apps."},
    {"name": "Terraform", "labels": ["Technology", "Tool"], "category": "Infrastructure as Code", "description": "Infrastructure as Code tool to build, change, and version cloud resources safely."},
    {"name": "AWS", "labels": ["Technology", "Infrastructure"], "category": "Cloud Platform", "description": "Amazon Web Services comprehensive on-demand cloud computing platform."},
    {"name": "GCP", "labels": ["Technology", "Infrastructure"], "category": "Cloud Platform", "description": "Google Cloud Platform suite of modular cloud computing and ML services."},
    {"name": "Vercel", "labels": ["Technology", "Infrastructure"], "category": "Deployment Platform", "description": "Frontend cloud platform optimized for serverless and edge compute execution."},
    {"name": "Prometheus", "labels": ["Technology", "Tool"], "category": "Observability", "description": "Open-source systems monitoring and alerting toolkit with dimensional time-series data."},
    {"name": "Grafana", "labels": ["Technology", "Tool"], "category": "Observability", "description": "Open source visualization and analytics platform for metric dashboards."},
    {"name": "gRPC", "labels": ["Technology", "Framework"], "category": "RPC Protocol", "description": "High-performance, open-source universal RPC framework based on Protocol Buffers."},
    {"name": "GraphQL", "labels": ["Technology", "Framework"], "category": "API Protocol", "description": "Query language for APIs and runtime for fulfilling queries with existing data."},
]

PROJECTS = [
    {"name": "OpenAGI Agent Fleet", "category": "Autonomous AI", "description": "Autonomous multi-agent task execution platform orchestrating distributed LLM workers."},
    {"name": "Stripe Global Billing Engine", "category": "Payment Engine", "description": "Multi-currency recurring subscription and invoice settlement engine handling billions."},
    {"name": "Vercel Edge Middleware", "category": "Edge Computing", "description": "Sub-millisecond edge routing and request rewriting network across 300+ global PoPs."},
    {"name": "Netflix Dynamic Personalizer", "category": "Recommendation System", "description": "Real-time collaborative filtering and movie artwork personalization engine."},
    {"name": "Uber Geospatial Dispatch Graph", "category": "Dispatch & Logistics", "description": "High-throughput graph traversal engine matching millions of riders with drivers per minute."},
    {"name": "Databricks Delta Lakehouse", "category": "Big Data Lakehouse", "description": "ACID transactional storage layer on top of object storage for analytical query engines."},
    {"name": "Cursor AI Developer Suite", "category": "AI DevTools", "description": "Next-generation IDE integrating neural code diffing and repository-wide context graphs."},
    {"name": "Cloudflare Zero Trust Shield", "category": "Perimeter Security", "description": "Identity-aware edge reverse proxy and malicious traffic mitigation engine."},
    {"name": "Spotify Social Discovery Graph", "category": "Audio Social Graph", "description": "Connected graph tracking artist collaborations, user listening habits, and playlists."},
    {"name": "BioGen Genomic Variant Graph", "category": "Genomics & BioTech", "description": "Biomedical graph tracking genetic mutations, protein interactions, and clinical trials."},
    {"name": "Figma Realtime Multi-User Canvas", "category": "Collaborative Design", "description": "CRDT-based real-time vector canvas rendering 60fps design collaboration in browser."},
    {"name": "Discord Voice & Gateway Cluster", "category": "Realtime Communications", "description": "Erlang/Elixir and Rust distributed cluster serving 10M+ concurrent voice channels."},
    {"name": "Shopify Flash-Sale Checkout", "category": "High-Scale E-Commerce", "description": "Resilient checkout pipeline handling 100,000 requests/second during Black Friday."},
    {"name": "Anthropic Constitutional Alignment Fleet", "category": "AI Safety & Alignment", "description": "Automated RLHF and constitutional AI training pipeline evaluating model safety."},
    {"name": "Supabase Realtime Postgres Engine", "category": "Backend as a Service", "description": "Elixir replication listener converting PostgreSQL WAL changes into real-time websockets."},
]

SKILLS = [
    {"name": "Graph Data Modeling", "category": "Database Architecture", "description": "Designing labeled property graphs, edge schemas, and traversal patterns."},
    {"name": "openCypher Optimization", "category": "Database Architecture", "description": "Writing parameterized, index-backed Cypher queries and analyzing query plans."},
    {"name": "Vector Similarity Search", "category": "AI/ML", "description": "Approximate nearest neighbors (ANN), HNSW indexing, and embedding pipelines."},
    {"name": "Async Python Concurrency", "category": "Backend Engineering", "description": "Event loops, asyncio coroutines, non-blocking I/O, and FastAPI async handlers."},
    {"name": "Distributed Consensus", "category": "Distributed Systems", "description": "Implementing Raft/Paxos quorum replication and split-brain resolution."},
    {"name": "Transformer Architecture", "category": "AI/ML", "description": "Multi-head attention mechanisms, KV-caching, and fine-tuning foundation models."},
    {"name": "GPU Kernel Optimization", "category": "AI/ML", "description": "CUDA C/C++ memory coalescing, tensor cores, and FlashAttention kernel tuning."},
    {"name": "Stream Processing", "category": "Data Engineering", "description": "Event-driven stream aggregation with Kafka, exactly-once semantics, and windowing."},
    {"name": "Zero Trust Security", "category": "Security", "description": "mTLS verification, micro-segmentation, and ephemeral cryptographic credentials."},
    {"name": "Prompt Engineering & RAG", "category": "AI/ML", "description": "Retrieval augmented generation, context window packing, and agentic tool use."},
    {"name": "React Server Components", "category": "Frontend Engineering", "description": "Zero-bundle-size server rendering, streaming SSR, and suspense boundaries."},
    {"name": "Microservices Orchestration", "category": "DevOps", "description": "Kubernetes manifest management, Helm charts, service meshes, and ingress routing."},
]

ROLES = [
    {"name": "AI/ML Platform Engineer", "category": "Engineering Role", "description": "Designs high-throughput model inference pipelines, vector search, and GPU clusters."},
    {"name": "Graph Database Architect", "category": "Engineering Role", "description": "Specializes in knowledge graphs, entity resolution, and openCypher query optimization."},
    {"name": "Full-Stack Web Architect", "category": "Engineering Role", "description": "Builds end-to-end scalable web applications with React, Next.js, and FastAPI backends."},
    {"name": "Distributed Systems Engineer", "category": "Engineering Role", "description": "Builds low-latency, fault-tolerant replication engines and high-scale RPC backends."},
    {"name": "Data Platform Architect", "category": "Engineering Role", "description": "Architects real-time streaming pipelines, lakehouses, and analytical storage."},
    {"name": "Cloud & DevOps SRE", "category": "Engineering Role", "description": "Manages Kubernetes fleets, CI/CD automation, observability, and zero-downtime releases."},
    {"name": "Security & Identity Engineer", "category": "Engineering Role", "description": "Designs zero-trust authentication, edge security firewalls, and cryptography layers."},
]


# ==============================================================================
# RELATIONSHIP DEFINITIONS
# ==============================================================================

# Project -> USES / BUILT_WITH -> Technology
PROJECT_TECH_RELATIONSHIPS = [
    # OpenAGI Agent Fleet
    ("OpenAGI Agent Fleet", "USES", "Python", {"layer": "core", "critical": True}),
    ("OpenAGI Agent Fleet", "USES", "FastAPI", {"layer": "backend", "critical": True}),
    ("OpenAGI Agent Fleet", "USES", "PyTorch", {"layer": "ai", "critical": True}),
    ("OpenAGI Agent Fleet", "USES", "LangChain", {"layer": "orchestration", "critical": True}),
    ("OpenAGI Agent Fleet", "USES", "CognoDB", {"layer": "memory_graph", "critical": True}),
    ("OpenAGI Agent Fleet", "USES", "Pinecone", {"layer": "vector_store", "critical": False}),
    ("OpenAGI Agent Fleet", "USES", "Docker", {"layer": "infra", "critical": True}),

    # Stripe Global Billing Engine
    ("Stripe Global Billing Engine", "USES", "Go", {"layer": "core", "critical": True}),
    ("Stripe Global Billing Engine", "USES", "PostgreSQL", {"layer": "database", "critical": True}),
    ("Stripe Global Billing Engine", "USES", "Redis", {"layer": "cache", "critical": True}),
    ("Stripe Global Billing Engine", "USES", "Kafka", {"layer": "event_stream", "critical": True}),
    ("Stripe Global Billing Engine", "USES", "Kubernetes", {"layer": "infra", "critical": True}),
    ("Stripe Global Billing Engine", "USES", "AWS", {"layer": "cloud", "critical": True}),

    # Vercel Edge Middleware
    ("Vercel Edge Middleware", "USES", "Rust", {"layer": "engine", "critical": True}),
    ("Vercel Edge Middleware", "USES", "TypeScript", {"layer": "runtime", "critical": True}),
    ("Vercel Edge Middleware", "USES", "Next.js", {"layer": "framework", "critical": True}),
    ("Vercel Edge Middleware", "USES", "Vercel", {"layer": "platform", "critical": True}),

    # Netflix Dynamic Personalizer
    ("Netflix Dynamic Personalizer", "USES", "Python", {"layer": "ai", "critical": True}),
    ("Netflix Dynamic Personalizer", "USES", "PyTorch", {"layer": "model", "critical": True}),
    ("Netflix Dynamic Personalizer", "USES", "Kafka", {"layer": "stream", "critical": True}),
    ("Netflix Dynamic Personalizer", "USES", "Redis", {"layer": "cache", "critical": True}),
    ("Netflix Dynamic Personalizer", "USES", "CognoDB", {"layer": "knowledge_graph", "critical": True}),
    ("Netflix Dynamic Personalizer", "USES", "AWS", {"layer": "cloud", "critical": True}),

    # Uber Geospatial Dispatch Graph
    ("Uber Geospatial Dispatch Graph", "USES", "Go", {"layer": "backend", "critical": True}),
    ("Uber Geospatial Dispatch Graph", "USES", "CognoDB", {"layer": "routing_graph", "critical": True}),
    ("Uber Geospatial Dispatch Graph", "USES", "Redis", {"layer": "live_geo_cache", "critical": True}),
    ("Uber Geospatial Dispatch Graph", "USES", "Kafka", {"layer": "events", "critical": True}),
    ("Uber Geospatial Dispatch Graph", "USES", "Kubernetes", {"layer": "infra", "critical": True}),

    # Databricks Delta Lakehouse
    ("Databricks Delta Lakehouse", "USES", "Rust", {"layer": "core_engine", "critical": True}),
    ("Databricks Delta Lakehouse", "USES", "Python", {"layer": "sdk", "critical": False}),
    ("Databricks Delta Lakehouse", "USES", "ClickHouse", {"layer": "analytics", "critical": False}),
    ("Databricks Delta Lakehouse", "USES", "Kubernetes", {"layer": "compute_fleet", "critical": True}),

    # Cursor AI Developer Suite
    ("Cursor AI Developer Suite", "USES", "TypeScript", {"layer": "frontend", "critical": True}),
    ("Cursor AI Developer Suite", "USES", "Python", {"layer": "ai_backend", "critical": True}),
    ("Cursor AI Developer Suite", "USES", "FastAPI", {"layer": "gateway", "critical": True}),
    ("Cursor AI Developer Suite", "USES", "CognoDB", {"layer": "codebase_graph", "critical": True}),
    ("Cursor AI Developer Suite", "USES", "Qdrant", {"layer": "vector_embeddings", "critical": True}),

    # Cloudflare Zero Trust Shield
    ("Cloudflare Zero Trust Shield", "USES", "Rust", {"layer": "edge_proxy", "critical": True}),
    ("Cloudflare Zero Trust Shield", "USES", "Go", {"layer": "control_plane", "critical": True}),
    ("Cloudflare Zero Trust Shield", "USES", "Redis", {"layer": "rate_limiting", "critical": True}),
    ("Cloudflare Zero Trust Shield", "USES", "Prometheus", {"layer": "telemetry", "critical": True}),

    # Spotify Social Discovery Graph
    ("Spotify Social Discovery Graph", "USES", "Python", {"layer": "graph_mining", "critical": True}),
    ("Spotify Social Discovery Graph", "USES", "CognoDB", {"layer": "social_graph", "critical": True}),
    ("Spotify Social Discovery Graph", "USES", "Kafka", {"layer": "listen_events", "critical": True}),
    ("Spotify Social Discovery Graph", "USES", "GCP", {"layer": "cloud", "critical": True}),

    # BioGen Genomic Variant Graph
    ("BioGen Genomic Variant Graph", "USES", "Python", {"layer": "bioinformatics", "critical": True}),
    ("BioGen Genomic Variant Graph", "USES", "CognoDB", {"layer": "mutation_graph", "critical": True}),
    ("BioGen Genomic Variant Graph", "USES", "PyTorch", {"layer": "drug_affinity", "critical": True}),
    ("BioGen Genomic Variant Graph", "USES", "PostgreSQL", {"layer": "clinical_records", "critical": True}),

    # Figma Realtime Canvas
    ("Figma Realtime Multi-User Canvas", "USES", "TypeScript", {"layer": "frontend", "critical": True}),
    ("Figma Realtime Multi-User Canvas", "USES", "React", {"layer": "ui", "critical": True}),
    ("Figma Realtime Multi-User Canvas", "USES", "Rust", {"layer": "wasm_renderer", "critical": True}),
    ("Figma Realtime Multi-User Canvas", "USES", "C++", {"layer": "geometry_engine", "critical": True}),

    # Discord Voice & Gateway Cluster
    ("Discord Voice & Gateway Cluster", "USES", "Rust", {"layer": "voice_gateway", "critical": True}),
    ("Discord Voice & Gateway Cluster", "USES", "Go", {"layer": "chat_router", "critical": True}),
    ("Discord Voice & Gateway Cluster", "USES", "Redis", {"layer": "presence", "critical": True}),
    ("Discord Voice & Gateway Cluster", "USES", "Prometheus", {"layer": "monitoring", "critical": True}),

    # Shopify Flash-Sale Checkout
    ("Shopify Flash-Sale Checkout", "USES", "React", {"layer": "buyer_ui", "critical": True}),
    ("Shopify Flash-Sale Checkout", "USES", "Tailwind CSS", {"layer": "styling", "critical": False}),
    ("Shopify Flash-Sale Checkout", "USES", "Go", {"layer": "order_pipeline", "critical": True}),
    ("Shopify Flash-Sale Checkout", "USES", "PostgreSQL", {"layer": "inventory_db", "critical": True}),
    ("Shopify Flash-Sale Checkout", "USES", "Kafka", {"layer": "event_queue", "critical": True}),

    # Anthropic Constitutional Alignment Fleet
    ("Anthropic Constitutional Alignment Fleet", "USES", "Python", {"layer": "pipeline", "critical": True}),
    ("Anthropic Constitutional Alignment Fleet", "USES", "PyTorch", {"layer": "rlhf", "critical": True}),
    ("Anthropic Constitutional Alignment Fleet", "USES", "CUDA", {"layer": "gpu_cluster", "critical": True}),
    ("Anthropic Constitutional Alignment Fleet", "USES", "Kubernetes", {"layer": "gpu_orchestration", "critical": True}),

    # Supabase Realtime Postgres Engine
    ("Supabase Realtime Postgres Engine", "USES", "PostgreSQL", {"layer": "core_storage", "critical": True}),
    ("Supabase Realtime Postgres Engine", "USES", "Rust", {"layer": "wal_parser", "critical": True}),
    ("Supabase Realtime Postgres Engine", "USES", "TypeScript", {"layer": "client_sdk", "critical": False}),
]

# Project -> BELONGS_TO -> Domain
PROJECT_DOMAIN_RELATIONSHIPS = [
    ("OpenAGI Agent Fleet", "Artificial Intelligence"),
    ("OpenAGI Agent Fleet", "Cloud & DevOps"),
    ("Stripe Global Billing Engine", "FinTech & Payments"),
    ("Stripe Global Billing Engine", "Distributed Systems"),
    ("Vercel Edge Middleware", "Web Platforms & Frontend"),
    ("Vercel Edge Middleware", "Developer Tooling"),
    ("Netflix Dynamic Personalizer", "Artificial Intelligence"),
    ("Netflix Dynamic Personalizer", "Data Platform & Analytics"),
    ("Uber Geospatial Dispatch Graph", "Distributed Systems"),
    ("Uber Geospatial Dispatch Graph", "Data Platform & Analytics"),
    ("Databricks Delta Lakehouse", "Data Platform & Analytics"),
    ("Databricks Delta Lakehouse", "Cloud & DevOps"),
    ("Cursor AI Developer Suite", "Developer Tooling"),
    ("Cursor AI Developer Suite", "Artificial Intelligence"),
    ("Cloudflare Zero Trust Shield", "Cybersecurity"),
    ("Cloudflare Zero Trust Shield", "Cloud & DevOps"),
    ("Spotify Social Discovery Graph", "Data Platform & Analytics"),
    ("Spotify Social Discovery Graph", "Web Platforms & Frontend"),
    ("BioGen Genomic Variant Graph", "Healthcare Tech"),
    ("BioGen Genomic Variant Graph", "Artificial Intelligence"),
    ("Figma Realtime Multi-User Canvas", "Web Platforms & Frontend"),
    ("Figma Realtime Multi-User Canvas", "Developer Tooling"),
    ("Discord Voice & Gateway Cluster", "Distributed Systems"),
    ("Shopify Flash-Sale Checkout", "FinTech & Payments"),
    ("Shopify Flash-Sale Checkout", "Web Platforms & Frontend"),
    ("Anthropic Constitutional Alignment Fleet", "Artificial Intelligence"),
    ("Supabase Realtime Postgres Engine", "Cloud & DevOps"),
    ("Supabase Realtime Postgres Engine", "Developer Tooling"),
]

# Project -> DEVELOPED_BY -> Company
PROJECT_COMPANY_RELATIONSHIPS = [
    ("OpenAGI Agent Fleet", "Wexa AI"),
    ("Stripe Global Billing Engine", "Stripe"),
    ("Vercel Edge Middleware", "Vercel"),
    ("Netflix Dynamic Personalizer", "Netflix"),
    ("Uber Geospatial Dispatch Graph", "Uber"),
    ("Databricks Delta Lakehouse", "Databricks"),
    ("Cloudflare Zero Trust Shield", "Cloudflare"),
    ("Spotify Social Discovery Graph", "Spotify"),
    ("Anthropic Constitutional Alignment Fleet", "Anthropic"),
]

# Technology -> DEPENDS_ON / RELATED_TO / SIMILAR_TO -> Technology
TECH_INTER_RELATIONSHIPS = [
    # Framework / Library dependencies
    ("FastAPI", "DEPENDS_ON", "Python", {"type": "runtime", "weight": 1.0}),
    ("Django", "DEPENDS_ON", "Python", {"type": "runtime", "weight": 1.0}),
    ("Next.js", "DEPENDS_ON", "React", {"type": "runtime", "weight": 1.0}),
    ("Next.js", "DEPENDS_ON", "TypeScript", {"type": "development", "weight": 0.9}),
    ("React", "DEPENDS_ON", "TypeScript", {"type": "types", "weight": 0.8}),
    ("PyTorch", "DEPENDS_ON", "Python", {"type": "binding", "weight": 1.0}),
    ("PyTorch", "DEPENDS_ON", "CUDA", {"type": "acceleration", "weight": 1.0}),
    ("TensorFlow", "DEPENDS_ON", "Python", {"type": "binding", "weight": 1.0}),
    ("TensorFlow", "DEPENDS_ON", "CUDA", {"type": "acceleration", "weight": 1.0}),
    ("LangChain", "DEPENDS_ON", "Python", {"type": "runtime", "weight": 1.0}),
    ("LlamaIndex", "DEPENDS_ON", "Python", {"type": "runtime", "weight": 1.0}),
    ("Hugging Face Transformers", "DEPENDS_ON", "PyTorch", {"type": "backend", "weight": 1.0}),
    ("vLLM", "DEPENDS_ON", "PyTorch", {"type": "backend", "weight": 1.0}),
    ("vLLM", "DEPENDS_ON", "CUDA", {"type": "kernel", "weight": 1.0}),
    ("scikit-learn", "DEPENDS_ON", "Python", {"type": "runtime", "weight": 1.0}),
    ("Kubernetes", "DEPENDS_ON", "Docker", {"type": "container_runtime", "weight": 0.9}),
    ("Kubernetes", "DEPENDS_ON", "Go", {"type": "implementation", "weight": 1.0}),
    ("Grafana", "DEPENDS_ON", "Prometheus", {"type": "data_source", "weight": 0.95}),

    # Related & Similar Technologies
    ("CognoDB", "RELATED_TO", "Neo4j", {"strength": 0.95, "context": "Both speak openCypher over Bolt protocol"}),
    ("CognoDB", "RELATED_TO", "FastAPI", {"strength": 0.85, "context": "Commonly paired for high-performance graph API services"}),
    ("CognoDB", "RELATED_TO", "Python", {"strength": 0.90, "context": "Official driver and SDK ecosystem"}),
    ("FastAPI", "RELATED_TO", "PostgreSQL", {"strength": 0.88, "context": "Standard async enterprise backend stack"}),
    ("FastAPI", "RELATED_TO", "Redis", {"strength": 0.82, "context": "Used for session caching and rate-limiting"}),
    ("Pinecone", "SIMILAR_TO", "Qdrant", {"alternative_to": True, "reason": "Managed SaaS vs Open-source Rust vector engines"}),
    ("PyTorch", "SIMILAR_TO", "TensorFlow", {"alternative_to": True, "reason": "Dynamic execution vs Static/XLA deep learning graphs"}),
    ("Next.js", "SIMILAR_TO", "Vue.js", {"alternative_to": True, "reason": "React vs Vue progressive web architectures"}),
    ("CognoDB", "RELATED_TO", "Pinecone", {"strength": 0.88, "context": "Graph + Vector hybrid retrieval for advanced RAG"}),
    ("Kafka", "RELATED_TO", "Redis", {"strength": 0.75, "context": "Event streaming alongside fast distributed cache"}),
    ("Rust", "RELATED_TO", "WebAssembly", {"strength": 0.92, "context": "Primary compilation target for high-performance in-browser execution"}),
]

# Technology -> BELONGS_TO -> Domain
TECH_DOMAIN_RELATIONSHIPS = [
    ("Python", "Artificial Intelligence"),
    ("Python", "Web Platforms & Frontend"),
    ("FastAPI", "Web Platforms & Frontend"),
    ("FastAPI", "Distributed Systems"),
    ("PyTorch", "Artificial Intelligence"),
    ("LangChain", "Artificial Intelligence"),
    ("CognoDB", "Data Platform & Analytics"),
    ("CognoDB", "Artificial Intelligence"),
    ("CognoDB", "Distributed Systems"),
    ("PostgreSQL", "Data Platform & Analytics"),
    ("Redis", "Distributed Systems"),
    ("Kafka", "Data Platform & Analytics"),
    ("Kafka", "Distributed Systems"),
    ("Rust", "Distributed Systems"),
    ("Rust", "Cybersecurity"),
    ("Go", "Cloud & DevOps"),
    ("Go", "Distributed Systems"),
    ("TypeScript", "Web Platforms & Frontend"),
    ("React", "Web Platforms & Frontend"),
    ("Next.js", "Web Platforms & Frontend"),
    ("Kubernetes", "Cloud & DevOps"),
    ("Docker", "Cloud & DevOps"),
    ("Pinecone", "Artificial Intelligence"),
    ("Qdrant", "Artificial Intelligence"),
    ("CUDA", "Artificial Intelligence"),
    ("Prometheus", "Cloud & DevOps"),
    ("Grafana", "Cloud & DevOps"),
    ("Terraform", "Cloud & DevOps"),
]

# Technology -> REQUIRES_SKILL -> Skill
TECH_SKILL_RELATIONSHIPS = [
    ("CognoDB", "Graph Data Modeling", {"proficiency": "advanced"}),
    ("CognoDB", "openCypher Optimization", {"proficiency": "advanced"}),
    ("Neo4j", "openCypher Optimization", {"proficiency": "advanced"}),
    ("FastAPI", "Async Python Concurrency", {"proficiency": "intermediate"}),
    ("PyTorch", "Transformer Architecture", {"proficiency": "advanced"}),
    ("CUDA", "GPU Kernel Optimization", {"proficiency": "advanced"}),
    ("Pinecone", "Vector Similarity Search", {"proficiency": "intermediate"}),
    ("Qdrant", "Vector Similarity Search", {"proficiency": "intermediate"}),
    ("Kafka", "Stream Processing", {"proficiency": "advanced"}),
    ("Kubernetes", "Microservices Orchestration", {"proficiency": "advanced"}),
    ("LangChain", "Prompt Engineering & RAG", {"proficiency": "intermediate"}),
    ("Next.js", "React Server Components", {"proficiency": "advanced"}),
    ("Rust", "Distributed Consensus", {"proficiency": "advanced"}),
]

# Role -> REQUIRES -> Skill
ROLE_SKILL_RELATIONSHIPS = [
    ("Graph Database Architect", "Graph Data Modeling", {"importance": "core"}),
    ("Graph Database Architect", "openCypher Optimization", {"importance": "core"}),
    ("AI/ML Platform Engineer", "Vector Similarity Search", {"importance": "core"}),
    ("AI/ML Platform Engineer", "Transformer Architecture", {"importance": "core"}),
    ("AI/ML Platform Engineer", "GPU Kernel Optimization", {"importance": "secondary"}),
    ("Full-Stack Web Architect", "Async Python Concurrency", {"importance": "core"}),
    ("Full-Stack Web Architect", "React Server Components", {"importance": "core"}),
    ("Distributed Systems Engineer", "Distributed Consensus", {"importance": "core"}),
    ("Distributed Systems Engineer", "Stream Processing", {"importance": "core"}),
    ("Data Platform Architect", "Stream Processing", {"importance": "core"}),
    ("Data Platform Architect", "Graph Data Modeling", {"importance": "secondary"}),
    ("Cloud & DevOps SRE", "Microservices Orchestration", {"importance": "core"}),
    ("Security & Identity Engineer", "Zero Trust Security", {"importance": "core"}),
]


# ==============================================================================
# SEED EXECUTION ENGINE
# ==============================================================================

def run_seed(clear_first: bool = False):
    """Executes the seed workflow against CognoDB."""
    print("=" * 70)
    print("🚀 TechGraph Seed Script — CognoDB Graph Population")
    print("=" * 70)
    print(f"Connecting to: {COGNODB_URI}")
    print(f"Username:      {COGNODB_USERNAME}")
    print(f"Database:      {COGNODB_DATABASE}")

    if not COGNODB_PASSWORD:
        print("\n❌ Error: COGNODB_PASSWORD environment variable is not set.")
        print("Please export COGNODB_PASSWORD or set it in your .env file.")
        sys.exit(1)

    t0 = time.time()
    try:
        driver = GraphDatabase.driver(
            COGNODB_URI,
            auth=(COGNODB_USERNAME, COGNODB_PASSWORD),
            connection_timeout=15.0,
        )
        driver.verify_connectivity()
        print("✅ CognoDB connection verified successfully.\n")
    except Exception as e:
        print(f"\n❌ Failed to connect to CognoDB: {e}")
        print("Please verify your COGNODB_URI, COGNODB_USERNAME, and COGNODB_PASSWORD.")
        sys.exit(1)

    with driver.session(database=COGNODB_DATABASE) as session:
        # Optional: Clear existing graph data
        if clear_first:
            print("⚠️  --clear flag provided. Removing existing nodes and relationships...")
            session.run("MATCH (n) DETACH DELETE n")
            print("🧹 Existing data cleared.\n")

        # Step 1: Create Domains
        print("📁 Seeding Domains...")
        for dom in DOMAINS:
            session.run("""
                MERGE (d:Domain {name: $name})
                SET d.category = $category,
                    d.description = $description
            """, **dom)
        print(f"   ✓ Seeded {len(DOMAINS)} Domain nodes.")

        # Step 2: Create Companies
        print("🏢 Seeding Companies...")
        for comp in COMPANIES:
            session.run("""
                MERGE (c:Company {name: $name})
                SET c.category = $category,
                    c.description = $description
            """, **comp)
        print(f"   ✓ Seeded {len(COMPANIES)} Company nodes.")

        # Step 3: Create Technologies & Sub-labels
        print("⚡ Seeding Technologies, Languages, Frameworks, and Databases...")
        for tech in TECHNOLOGIES:
            labels_str = ":".join(tech["labels"])
            session.run(f"""
                MERGE (t:{labels_str} {{name: $name}})
                SET t.category = $category,
                    t.description = $description
            """, name=tech["name"], category=tech["category"], description=tech["description"])
        print(f"   ✓ Seeded {len(TECHNOLOGIES)} Technology nodes.")

        # Step 4: Create Projects
        print("🚀 Seeding Production Projects...")
        for proj in PROJECTS:
            session.run("""
                MERGE (p:Project {name: $name})
                SET p.category = $category,
                    p.description = $description
            """, **proj)
        print(f"   ✓ Seeded {len(PROJECTS)} Project nodes.")

        # Step 5: Create Skills
        print("💡 Seeding Technical Skills...")
        for skill in SKILLS:
            session.run("""
                MERGE (s:Skill {name: $name})
                SET s.category = $category,
                    s.description = $description
            """, **skill)
        print(f"   ✓ Seeded {len(SKILLS)} Skill nodes.")

        # Step 6: Create Roles
        print("👥 Seeding Engineering Roles...")
        for role in ROLES:
            session.run("""
                MERGE (r:Role {name: $name})
                SET r.category = $category,
                    r.description = $description
            """, **role)
        print(f"   ✓ Seeded {len(ROLES)} Role nodes.")

        # Step 7: Create Project -> USES -> Technology relationships
        print("🔗 Linking Projects to Technologies (USES)...")
        for proj_name, rel, tech_name, props in PROJECT_TECH_RELATIONSHIPS:
            session.run("""
                MATCH (p:Project {name: $proj_name})
                MATCH (t:Technology {name: $tech_name})
                MERGE (p)-[r:USES]->(t)
                SET r.layer = $layer,
                    r.critical = $critical
            """, proj_name=proj_name, tech_name=tech_name, layer=props.get("layer", "core"), critical=props.get("critical", True))
        print(f"   ✓ Seeded {len(PROJECT_TECH_RELATIONSHIPS)} Project-Technology relationships.")

        # Step 8: Create Project -> BELONGS_TO -> Domain
        print("🔗 Linking Projects to Domains (BELONGS_TO)...")
        for proj_name, dom_name in PROJECT_DOMAIN_RELATIONSHIPS:
            session.run("""
                MATCH (p:Project {name: $proj_name})
                MATCH (d:Domain {name: $dom_name})
                MERGE (p)-[r:BELONGS_TO]->(d)
            """, proj_name=proj_name, dom_name=dom_name)
        print(f"   ✓ Seeded {len(PROJECT_DOMAIN_RELATIONSHIPS)} Project-Domain relationships.")

        # Step 9: Create Project -> DEVELOPED_BY -> Company
        print("🔗 Linking Projects to Companies (DEVELOPED_BY)...")
        for proj_name, comp_name in PROJECT_COMPANY_RELATIONSHIPS:
            session.run("""
                MATCH (p:Project {name: $proj_name})
                MATCH (c:Company {name: $comp_name})
                MERGE (p)-[r:DEVELOPED_BY]->(c)
            """, proj_name=proj_name, comp_name=comp_name)
        print(f"   ✓ Seeded {len(PROJECT_COMPANY_RELATIONSHIPS)} Project-Company relationships.")

        # Step 10: Create Technology -> DEPENDS_ON / RELATED_TO / SIMILAR_TO -> Technology
        print("🔗 Linking Inter-Technology Relationships (DEPENDS_ON, RELATED_TO, SIMILAR_TO)...")
        for t1, rel_type, t2, props in TECH_INTER_RELATIONSHIPS:
            session.run(f"""
                MATCH (a:Technology {{name: $t1}})
                MATCH (b:Technology {{name: $t2}})
                MERGE (a)-[r:{rel_type}]->(b)
                SET r += $props
            """, t1=t1, t2=t2, props=props)
        print(f"   ✓ Seeded {len(TECH_INTER_RELATIONSHIPS)} Inter-Technology relationships.")

        # Step 11: Create Technology -> BELONGS_TO -> Domain
        print("🔗 Linking Technologies to Domains...")
        for tech_name, dom_name in TECH_DOMAIN_RELATIONSHIPS:
            session.run("""
                MATCH (t:Technology {name: $tech_name})
                MATCH (d:Domain {name: $dom_name})
                MERGE (t)-[r:BELONGS_TO]->(d)
            """, tech_name=tech_name, dom_name=dom_name)
        print(f"   ✓ Seeded {len(TECH_DOMAIN_RELATIONSHIPS)} Technology-Domain relationships.")

        # Step 12: Create Technology -> REQUIRES_SKILL -> Skill
        print("🔗 Linking Technologies to Skills...")
        for tech_name, skill_name, props in TECH_SKILL_RELATIONSHIPS:
            session.run("""
                MATCH (t:Technology {name: $tech_name})
                MATCH (s:Skill {name: $skill_name})
                MERGE (t)-[r:REQUIRES_SKILL]->(s)
                SET r.proficiency = $proficiency
            """, tech_name=tech_name, skill_name=skill_name, proficiency=props.get("proficiency", "intermediate"))
        print(f"   ✓ Seeded {len(TECH_SKILL_RELATIONSHIPS)} Technology-Skill relationships.")

        # Step 13: Create Role -> REQUIRES -> Skill
        print("🔗 Linking Roles to Skills...")
        for role_name, skill_name, props in ROLE_SKILL_RELATIONSHIPS:
            session.run("""
                MATCH (r:Role {name: $role_name})
                MATCH (s:Skill {name: $skill_name})
                MERGE (r)-[rel:REQUIRES]->(s)
                SET rel.importance = $importance
            """, role_name=role_name, skill_name=skill_name, importance=props.get("importance", "core"))
        print(f"   ✓ Seeded {len(ROLE_SKILL_RELATIONSHIPS)} Role-Skill relationships.")

        # Verification stats
        node_res = session.run("MATCH (n) RETURN count(n) AS total_nodes").single()
        rel_res = session.run("MATCH ()-[r]->() RETURN count(r) AS total_rels").single()
        total_nodes = node_res["total_nodes"] if node_res else 0
        total_rels = rel_res["total_rels"] if rel_res else 0

    driver.close()
    elapsed = round(time.time() - t0, 2)
    print("\n" + "=" * 70)
    print(f"✨ CognoDB Seeding Complete in {elapsed}s!")
    print(f"📊 Graph Totals: {total_nodes} Nodes | {total_rels} Relationships")
    print("=" * 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed CognoDB with realistic TechGraph dataset.")
    parser.add_argument("--clear", action="store_true", help="Clear existing graph nodes before seeding.")
    args = parser.parse_args()
    run_seed(clear_first=args.clear)
