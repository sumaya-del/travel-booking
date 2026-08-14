"""Storage layer for the Travel Booking Management System.

The application only talks to the interface defined in :mod:`storage.base`.
Two backends implement it today:

* :class:`SqliteStorage` — local SQLite (zero external setup).
* :class:`SupabaseStorage` — Supabase PostgreSQL via PostgREST.

Routes and templates never change: they always use ``current_app.storage``.
The active backend is chosen automatically in :func:`build_storage`.
"""

import os

from .base import BookingStorage
from .sqlite import SqliteStorage

__all__ = ["BookingStorage", "SqliteStorage"]


def build_storage(app):
    """Return the storage backend for the given Flask app.

    Selection:
      * ``STORAGE_BACKEND=sqlite``        -> SQLite (forced)
      * ``STORAGE_BACKEND=supabase``      -> Supabase (forced)
      * ``STORAGE_BACKEND=auto`` (default)-> Supabase when URL + key are set,
                                            otherwise SQLite.
    """
    backend = app.config.get("STORAGE_BACKEND", "auto").lower()

    def _supabase():
        from .supabase import SupabaseStorage

        return SupabaseStorage(
            url=app.config["SUPABASE_URL"],
            anon_key=app.config["SUPABASE_ANON_KEY"],
        )

    if backend == "supabase":
        return _supabase()
    if backend == "sqlite":
        return SqliteStorage(app.config["DB_PATH"])

    # auto
    if app.config.get("SUPABASE_URL") and app.config.get("SUPABASE_ANON_KEY"):
        return _supabase()
    return SqliteStorage(app.config["DB_PATH"])