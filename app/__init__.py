from flask import Flask, flash, redirect, url_for
from flask_login import current_user, logout_user
from app.config import Config
from app.extensions import db, login_manager, csrf


def create_app(config_class=Config):
    """Application factory for the Online Auction System."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    @app.before_request
    def reject_inactive_session():
        if current_user.is_authenticated and current_user.account_status != "active":
            logout_user()
            flash("Your account has been deactivated. Please contact an administrator.", "danger")
            return redirect(url_for("auth.login"))

    from app.auth.routes import auth_bp
    from app.auctions.routes import auctions_bp
    from app.admin.routes import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(auctions_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")

    from flask import render_template

    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template("errors/403.html", page_title="403 Forbidden"), 403

    @app.errorhandler(404)
    def not_found_error(error):
        return render_template("errors/404.html", page_title="404 Not Found"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html", page_title="500 Server Error"), 500

    return app
