"""Pytest configuration and test fixtures with mock database sessions."""
import os
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

# Set environment variables for testing before app import
os.environ["COGNODB_URI"] = "bolt+s://test.databases.cognodb.com"
os.environ["COGNODB_USERNAME"] = "test_user"
os.environ["COGNODB_PASSWORD"] = "test_password"
os.environ["COGNODB_DATABASE"] = "neo4j"
os.environ["APP_ENV"] = "test"

from app.main import app


@pytest.fixture
def client():
    """FastAPI TestClient instance."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def mock_neo4j_session():
    """Mock context manager yielding a mock Neo4j session."""
    session = MagicMock()
    with patch("app.services.graph_service.get_session") as mock_get_session:
        mock_get_session.return_value.__enter__.return_value = session
        yield session


@pytest.fixture
def mock_cypher_lab_session():
    """Mock session specifically for app.routes.cypher_lab."""
    session = MagicMock()
    with patch("app.routes.cypher_lab.get_session") as mock_get_session:
        mock_get_session.return_value.__enter__.return_value = session
        yield session
