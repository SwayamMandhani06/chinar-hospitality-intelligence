"""Import all mapped tables for Alembic and the application."""

from . import inventory, observations, operations, registry, sales
from .base import Base

__all__ = ["Base", "inventory", "observations", "operations", "registry", "sales"]
