"""Tests for the health check and status endpoints."""
from unittest.mock import patch


def test_health_endpoint_healthy(client):
    """Test health check when CognoDB is connected."""
    with patch("app.routes.health.verify_connection", return_value=(True, None)):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"
        assert "version" in data
        assert "timestamp" in data


def test_health_endpoint_degraded(client):
    """Test health check when CognoDB is unreachable (degraded mode)."""
    with patch("app.routes.health.verify_connection", return_value=(False, "Connection timed out")):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["database"] == "unavailable"
        assert "Connection timed out" in data["message"]
