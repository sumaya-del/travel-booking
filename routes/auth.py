"""Local authentication routes.

Uses Flask sessions and hashed passwords (Werkzeug security). The system allows
exactly one account — the demo user (see app.py) — so sign-up is disabled and
only that account's credentials can log in.
"""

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
from werkzeug.security import check_password_hash

auth_bp = Blueprint("auth", __name__)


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


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("dashboard.index"))