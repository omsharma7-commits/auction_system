from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from sqlalchemy import or_

from app.extensions import db
from app.models import User
from app.utils import validate_registration

auth_bp = Blueprint("auth", __name__)


def _redirect_for_role(user):
    if user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("auctions.list_auctions"))


def _is_safe_next_url(target):
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == "" and target.startswith("/")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return _redirect_for_role(current_user)

    form_data = {"name": "", "email": "", "phone": "", "username": ""}

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        form_data = {
            "name": name,
            "email": email,
            "phone": phone,
            "username": username,
        }

        errors = validate_registration(
            name, email, phone, username, password, confirm_password
        )

        if not errors:
            if User.query.filter(db.func.lower(User.username) == username.lower()).first():
                errors.append("Username is already taken.")
            if User.query.filter(db.func.lower(User.email) == email.lower()).first():
                errors.append("Email is already registered.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "auth/register.html", page_title="Register", form_data=form_data
            ), 400

        user = User(
            name=name,
            email=email,
            phone=phone,
            username=username,
            role="user",
            account_status="active",
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Account created successfully", "success")
        return redirect(url_for("auth.login"))

    return render_template(
        "auth/register.html", page_title="Register", form_data=form_data
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_for_role(current_user)

    identifier = ""

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        if not identifier or not password:
            flash("Please enter both username/email and password.", "danger")
            return render_template(
                "auth/login.html", page_title="Login", identifier=identifier
            ), 400

        user = User.query.filter(
            or_(
                db.func.lower(User.username) == identifier.lower(),
                db.func.lower(User.email) == identifier.lower(),
            )
        ).first()

        if user is None:
            flash("Invalid username or email.", "danger")
            return render_template(
                "auth/login.html", page_title="Login", identifier=identifier
            ), 401

        if not user.check_password(password):
            flash("Incorrect password. Please try again.", "danger")
            return render_template(
                "auth/login.html", page_title="Login", identifier=identifier
            ), 401

        if user.account_status != "active":
            flash(
                "Your account is inactive and has been blocked. Please contact an administrator.",
                "danger",
            )
            return render_template(
                "auth/login.html", page_title="Login", identifier=identifier
            ), 403

        login_user(user)
        flash(f"Welcome back, {user.name}!", "success")

        next_url = request.args.get("next")
        if _is_safe_next_url(next_url):
            return redirect(next_url)
        return _redirect_for_role(user)

    return render_template("auth/login.html", page_title="Login", identifier=identifier)


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    if current_user.is_authenticated:
        logout_user()
        flash("Logged out", "info")
    return redirect(url_for("auth.login"))
