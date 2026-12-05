import os
from pathlib import Path

from flask import Flask, g, render_template, request
from flask_login import current_user
from werkzeug.middleware.proxy_fix import ProxyFix

from config import CONFIGS
from app.extensions import csrf, db, limiter, login_manager, migrate
from app.models import Notification, User
from app.security import apply_security_headers


def create_app(config_name=None):
    app = Flask(__name__, instance_relative_config=True)
    env = config_name or os.getenv("FLASK_ENV", "development")
    config_class = CONFIGS.get(env, CONFIGS["development"])
    if env == "production" and hasattr(config_class, "validate"):
        config_class.validate()
    app.config.from_object(config_class)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    from app.auth.routes import bp as auth_bp
    from app.client.routes import bp as client_bp
    from app.municipal.routes import bp as municipal_bp
    from app.verifier.routes import bp as verifier_bp
    from app.admin.routes import bp as admin_bp
    from app.api.routes import bp as api_bp
    from app.support.routes import bp as support_bp
    from app.finance.routes import bp as finance_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(client_bp)
    app.register_blueprint(municipal_bp)
    app.register_blueprint(verifier_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(support_bp)
    app.register_blueprint(finance_bp)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_globals():
        from app.services.view_service import page_url
        unread = 0
        if current_user.is_authenticated:
            unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        live_endpoints = {"admin.dashboard", "admin.users", "admin.offices", "admin.locations", "admin.audit_logs", "admin.settings",
                          "municipal.dashboard", "municipal.applications", "municipal.cedulas", "municipal.payments", "municipal.reports", "municipal.verification_activity",
                          "client.dashboard", "client.applications", "client.cedulas", "client.payments", "finance.client_distribution", "finance.overview"}
        return {"unread_notifications": unread, "table_page": getattr(g, "table_page", None), "page_url": page_url,
                "live_page": request.endpoint in live_endpoints and request.method == "GET"}

    @app.after_request
    def security_headers(response):
        return apply_security_headers(response)

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def too_large(error):
        return render_template("errors/413.html"), 413

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    from app.cli import register_commands
    register_commands(app)
    return app
