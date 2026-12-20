import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///tasks.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        APP_VERSION=os.environ.get("APP_VERSION", "1.0.0"),
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from . import auth, categories, tasks

    app.register_blueprint(auth.bp)
    app.register_blueprint(tasks.bp)
    app.register_blueprint(categories.bp)

    @app.route("/health")
    def health():
        return {"status": "ok", "version": app.config["APP_VERSION"]}

    @app.context_processor
    def inject_version():
        return {"version": app.config["APP_VERSION"]}

    with app.app_context():
        db.create_all()

    return app