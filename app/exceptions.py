"""Domain-specific exceptions and error definitions for TechGraph."""
from typing import Any, Dict, Optional


class TechGraphException(Exception):
    """Base exception class for all TechGraph application errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class DatabaseUnavailableError(TechGraphException):
    """Raised when the CognoDB / Neo4j database cannot be reached."""
    pass


class DatabaseQueryError(TechGraphException):
    """Raised when a Cypher query execution fails."""
    pass


class EntityNotFoundError(TechGraphException):
    """Raised when a requested graph node/entity is not found."""
    pass


class InvalidParameterError(TechGraphException):
    """Raised when query parameters or filters are invalid."""
    pass


class PathNotFoundError(TechGraphException):
    """Raised when no path exists between two graph nodes."""
    pass
