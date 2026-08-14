"""Local authentication routes.

Uses Flask sessions and hashed passwords (Werkzeug security). The storage layer
keeps this swappable — Supabase Auth can replace it later without changing the
templates or the session-based flow.
"""

import re

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

auth_bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _load_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return current_app.storage.get_user(user_id)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("customers.profile"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        user = current_app.storage.get_user_by_email(email)
        if user is None or not check_password_hash(user.password_hash, password):
            flash("Invalid email or password.", "danger")
            return render_template("login.html", email=email), 401

        session.clear()
        session["user_id"] = user.id
        flash(f"Welcome back, {user.full_name}!", "success")
        return redirect(url_for("customers.profile"))

    return render_template("login.html", email="")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("customers.profile"))

    errors = {}
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""

        if not full_name:
            errors["full_name"] = "Full name is required."
        if not EMAIL_RE.match(email):
            errors["email"] = "Enter a valid email address."
        elif current_app.storage.get_user_by_email(email):
            errors["email"] = "An account with this email already exists."
        if len(password) < 6:
            errors["password"] = "Password must be at least 6 characters."
        elif password != confirm:
            errors["confirm_password"] = "Passwords do not match."

        if errors:
            for message in errors.values():
                flash(message, "danger")
            return (
                render_template(
                    "register.html",
                    errors=errors,
                    values={"full_name": full_name, "email": email, "phone": phone},
                ),
                400,
            )

        user = current_app.storage.create_user(
            full_name=full_name,
            email=email,
            phone=phone,
            password_hash=generate_password_hash(password),
        )
        session.clear()
        session["user_id"] = user.id
        flash(f"Account created. Welcome, {user.full_name}!", "success")
        return redirect(url_for("customers.profile"))

    return render_template("register.html", errors={}, values={})


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("dashboard.index"))