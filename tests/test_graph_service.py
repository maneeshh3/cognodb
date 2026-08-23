"""Tests for graph business logic, shortest path, recommendations, and blast radius."""
from unittest.mock import MagicMock
from app.services.graph_service import GraphService


def test_find_shortest_path_success(mock_neo4j_session):
    """Test shortest path computation between two nodes."""
    mock_record = {
        "nodes": [
            {"id": "PyTorch", "name": "PyTorch", "label": "Technology", "labels": ["Technology"], "category": "AI", "description": "DL", "properties": {}},
            {"id": "OpenAGI", "name": "OpenAGI", "label": "Project", "labels": ["Project"], "category": "AI", "description": "Agent", "properties": {}},
            {"id": "FastAPI", "name": "FastAPI", "label": "Technology", "labels": ["Technology"], "category": "Web", "description": "API", "properties": {}},
        ],
        "edges": [
            {"id": "1", "source": "OpenAGI", "target": "PyTorch", "type": "USES", "properties": {}},
            {"id": "2", "source": "OpenAGI", "target": "FastAPI", "type": "USES", "properties": {}},
        ]
    }
    
    mock_result = MagicMock()
    mock_result.single.return_value = mock_record
    mock_neo4j_session.run.return_value = mock_result

    resp = GraphService.find_shortest_path("PyTorch", "FastAPI")
    assert resp.source_name == "PyTorch"
    assert resp.target_name == "FastAPI"
    assert resp.paths_found == 1
    assert resp.paths[0].length == 2
    assert "PyTorch" in resp.paths[0].explanation
    assert "FastAPI" in resp.paths[0].explanation


def test_get_recommendations_success(mock_neo4j_session):
    """Test explainable recommendations scoring and reasoning."""
    mock_records = [
        {
            "name": "FastAPI",
            "label": "Technology",
            "category": "Backend Framework",
            "description": "Async framework",
            "score": 12.5,
            "shared_projects": ["OpenAGI Agent Fleet", "Cursor AI Suite"],
            "shared_skills": ["Async Python Concurrency"],
            "shared_domains": ["Artificial Intelligence"],
        }
    ]
    mock_neo4j_session.run.return_value = mock_records

    resp = GraphService.get_recommendations("PyTorch", limit=5)
    assert resp.target_entity == "PyTorch"
    assert resp.total == 1
    rec = resp.recommendations[0]
    assert rec.name == "FastAPI"
    assert rec.score == 12.5
    assert len(rec.reasons) >= 1
    assert "OpenAGI Agent Fleet" in rec.reasons[0]


def test_blast_radius_impact_success(mock_neo4j_session):
    """Test architectural blast radius tracing across projects, skills, and roles."""
    mock_record = {
        "target_name": "Kafka",
        "target_label": "Technology",
        "dependent_techs": [],
        "affected_projects": [
            {"id": "Stripe", "name": "Stripe Global Billing Engine", "label": "Project", "relationship": "USES", "hop_level": 1, "severity": "high", "context": "Event pipeline"}
        ],
        "affected_skills": [
            {"id": "StreamProc", "name": "Stream Processing", "label": "Skill", "relationship": "REQUIRES_SKILL", "hop_level": 1, "severity": "medium", "context": "Stream skill"}
        ],
        "affected_roles": [
            {"id": "DataArch", "name": "Data Platform Architect", "label": "Role", "relationship": "REQUIRES", "hop_level": 2, "severity": "low", "context": "Data architect role"}
        ]
    }
    
    mock_result = MagicMock()
    mock_result.single.return_value = mock_record
    mock_neo4j_session.run.return_value = mock_result

    resp = GraphService.get_blast_radius("Kafka")
    assert resp.target_entity == "Kafka"
    assert resp.total_affected_projects == 1
    assert resp.total_affected_skills == 1
    assert resp.total_affected_roles == 1
    assert "Stripe Global Billing Engine" in resp.summary
