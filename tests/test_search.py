"""Tests for search and entity retrieval endpoints."""
from unittest.mock import MagicMock


def test_search_entities_success(client, mock_neo4j_session):
    """Test searching entities returns mapped search results."""
    mock_record = {
        "id": "FastAPI",
        "name": "FastAPI",
        "primary_label": "Framework",
        "labels": ["Technology", "Framework"],
        "category": "Backend Framework",
        "description": "Modern Python framework",
        "properties": {"description": "Modern Python framework"},
        "degree": 12,
        "match_score": 10.0,
    }
    mock_neo4j_session.run.return_value = [mock_record]

    response = client.get("/api/search?q=FastAPI")
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "FastAPI"
    assert data["total"] == 1
    assert len(data["results"]) == 1
    assert data["results"][0]["name"] == "FastAPI"
    assert data["results"][0]["label"] == "Framework"


def test_search_empty_query_validation(client):
    """Test validation error when query parameter is missing or empty."""
    response = client.get("/api/search?q=")
    assert response.status_code == 422  # Pydantic Query min_length validation


def test_get_entity_not_found(client, mock_neo4j_session):
    """Test 404 response when entity does not exist."""
    mock_neo4j_session.run.return_value = []

    response = client.get("/api/entities/NonExistentTool")
    assert response.status_code == 404
    data = response.json()
    assert data["error"] == "EntityNotFound"
