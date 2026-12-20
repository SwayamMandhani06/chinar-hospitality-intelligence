"""Import all mapped tables for Alembic and the application."""

from . import customers, forecast, inventory, observations, operations, registry, sales
from .base import Base

__all__ = [
    "Base",
    "customers",
    "forecast",
    "inventory",
    "observations",
    "operations",
    "registry",
    "sales",
]
