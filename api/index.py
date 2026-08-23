"""Vercel Serverless entrypoint for TechGraph FastAPI application."""
import sys
from pathlib import Path

# Add project root to Python sys.path so 'app' module resolves smoothly in serverless runtime
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from app.main import app

# Export ASGI app for Vercel
__all__ = ["app"]
