"""Routes package for TechGraph."""
from app.routes.health import router as health_router
from app.routes.stats import router as stats_router
from app.routes.search import router as search_router
from app.routes.graph import router as graph_router
from app.routes.path import router as path_router
from app.routes.recommendations import router as recommendations_router
from app.routes.analytics import router as analytics_router
from app.routes.cypher_lab import router as cypher_lab_router

__all__ = [
    "health_router",
    "stats_router",
    "search_router",
    "graph_router",
    "path_router",
    "recommendations_router",
    "analytics_router",
    "cypher_lab_router",
]
