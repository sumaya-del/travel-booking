"""Route blueprints for the Travel Booking Management System."""

from .auth import auth_bp
from .dashboard import dashboard_bp
from .bookings import bookings_bp
from .customers import customers_bp

__all__ = ["auth_bp", "dashboard_bp", "bookings_bp", "customers_bp"]
