"""Import all mapped tables for Alembic and the application."""

from . import forecast, inventory, observations, operations, registry, sales
from .base import Base

__all__ = ["Base", "forecast", "inventory", "observations", "operations", "registry", "sales"]
