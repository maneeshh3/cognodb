"""Integration tests for API endpoints, analytics, and Cypher showcase runner."""
from unittest.mock import MagicMock


def test_get_stats_route(client, mock_neo4j_session):
    """Test /api/stats endpoint."""
    # 1. node_res
    mock_node_res = [{"label": "Technology", "count": 25}, {"label": "Project", "count": 10}]
    # 2. rel_res
    mock_rel_res = [{"rel_type": "USES", "count": 40}]
    # 3. hub_res
    mock_hub_res = [{"name": "Python", "label": "Technology", "category": "Language", "degree": 18}]

    mock_neo4j_session.run.side_effect = [mock_node_res, mock_rel_res, mock_hub_res]

    response = client.get("/api/stats")
    assert response.status_code == 200
    data = response.json()
    assert data["total_nodes"] == 35
    assert data["total_relationships"] == 40
    assert len(data["top_hubs"]) == 1
    assert data["top_hubs"][0]["name"] == "Python"


def test_get_cypher_showcase_catalog(client):
    """Test /api/cypher/showcase returns catalog of 10 queries."""
    response = client.get("/api/cypher/showcase")
    assert response.status_code == 200
    queries = response.json()
    assert len(queries) == 10
    query_ids = [q["id"] for q in queries]
    assert "search" in query_ids
    assert "shortest_path" in query_ids
    assert "relational_awkward" in query_ids
    assert "blast_radius" in query_ids


def test_execute_cypher_showcase_query(client, mock_cypher_lab_session):
    """Test /api/cypher/execute runs a query with parameters."""
    mock_cypher_lab_session.run.return_value = [{"ping": 1}]

    response = client.post("/api/cypher/execute", json={"query_id": "search", "params": {"query": "Python"}})
    assert response.status_code == 200
    data = response.json()
    assert data["query_id"] == "search"
    assert data["record_count"] == 1
    assert "execution_time_ms" in data


def test_execute_unknown_cypher_query(client):
    """Test /api/cypher/execute handles unknown query_id gracefully."""
    response = client.post("/api/cypher/execute", json={"query_id": "invalid_id"})
    assert response.status_code == 400
    assert "Unknown query_id" in response.json()["detail"]
