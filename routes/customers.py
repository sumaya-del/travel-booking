"""Customers and profile routes.

The Customers page is built entirely from real customer/contact information
attached to bookings. No customers are ever seeded or fabricated.

The Profile page shows the signed-in user's real account details and lets them
edit their name, email, phone, and password. Guests see a professional prompt
to sign in.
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

customers_bp = Blueprint("customers", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@customers_bp.route("/customers")
def customers():
    customers_list = current_app.storage.get_customers()
    return render_template("customers.html", customers=customers_list)


@customers_bp.route("/customers/delete", methods=["POST"])
def delete_customer():
    name = (request.form.get("customer_name") or "").strip()
    phone = (request.form.get("customer_phone") or "").strip()
    email = (request.form.get("customer_email") or "").strip()

    if not name:
        flash("Could not delete the customer: name is missing.", "danger")
        return redirect(url_for("customers.customers"))

    count = current_app.storage.delete_customer(name, phone, email)
    if count:
        flash(
            f"Customer {name}'s {count} booking{'s' if count != 1 else ''} "
            f"were deleted.",
            "success",
        )
    else:
        flash(f"No bookings found for customer {name}.", "warning")
    return redirect(url_for("customers.customers"))


@customers_bp.route("/profile")
def profile():
    user_id = session.get("user_id")
    user = current_app.storage.get_user(user_id) if user_id else None
    return render_template("profile.html", user=user, errors={})


@customers_bp.route("/profile/update", methods=["POST"])
def profile_update():
    user_id = session.get("user_id")
    user = current_app.storage.get_user(user_id) if user_id else None
    if user is None:
        flash("Please sign in to update your profile.", "warning")
        return redirect(url_for("auth.login"))

    storage = current_app.storage
    errors = {}

    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    phone = (request.form.get("phone") or "").strip()
    current_password = request.form.get("current_password") or ""
    new_password = request.form.get("new_password") or ""
    confirm_password = request.form.get("confirm_password") or ""

    # Validate identity before allowing any change.
    if not check_password_hash(user.password_hash, current_password):
        errors["current_password"] = "Current password is incorrect."

    if not full_name:
        errors["full_name"] = "Full name is required."
    if not EMAIL_RE.match(email):
        errors["email"] = "Enter a valid email address."
    else:
        existing = storage.get_user_by_email(email)
        if existing and existing.id != user.id:
            errors["email"] = "An account with this email already exists."

    if new_password:
        if len(new_password) < 6:
            errors["new_password"] = "New password must be at least 6 characters."
        elif new_password != confirm_password:
            errors["confirm_password"] = "Passwords do not match."

    if errors:
        for message in errors.values():
            flash(message, "danger")
        return render_template("profile.html", user=user, errors=errors), 400

    user.full_name = full_name
    user.email = email
    user.phone = phone
    if new_password:
        user.password_hash = generate_password_hash(new_password)
    storage.update_user(user)
    flash("Profile updated successfully.", "success")
    return redirect(url_for("customers.profile"))