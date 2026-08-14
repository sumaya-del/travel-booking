"""User account model.

Authentication today is local (SQLite + hashed passwords via Werkzeug, which
ships with Flask). The storage interface keeps it swappable: later this model
can be backed by a Supabase Auth user.
"""

from dataclasses import dataclass

ROLE_LABELS = {
    "user": "User",
    "admin": "Administrator",
}


@dataclass
class User:
    id: int | None = None
    full_name: str = ""
    email: str = ""
    phone: str = ""
    password_hash: str = ""
    role: str = "user"
    created_at: str = ""
    updated_at: str = ""

    @property
    def is_authenticated(self) -> bool:
        return self.id is not None

    @property
    def role_label(self) -> str:
        return ROLE_LABELS.get(self.role, self.role)
