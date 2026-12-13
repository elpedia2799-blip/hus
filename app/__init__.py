
import os
import click

from flask import Flask
from flask_admin import Admin
from flask_admin.theme import Bootstrap4Theme

from .extensions import (
    db,
    migrate,
    login_manager,
    csrf,
    mail
)

from .models import User


def create_app():
    app = Flask(__name__)

    # Load application configuration
    app.config.from_object("config.Config")

    # Create uploads directory
    os.makedirs(
        app.config["UPLOAD_FOLDER"],
        exist_ok=True
    )

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)

    # Login configuration
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    # Register application blueprints
    from .main import main_bp
    from .auth import auth_bp
    from .members import members_bp
    from .executives import executives_bp
    from .events import events_bp
    from .news import news_bp
    from .resources import resources_bp
    from .gallery import gallery_bp
    from .contact import contact_bp

    blueprints = (
        main_bp,
        auth_bp,
        members_bp,
        executives_bp,
        events_bp,
        news_bp,
        resources_bp,
        gallery_bp,
        contact_bp
    )

    for blueprint in blueprints:
        app.register_blueprint(blueprint)

    # Flask-Admin configuration
    from .admin.views import (
        SecureModelView,
        AdminHomeView
    )

    from .models import (
        MemberProfile,
        Executive,
        Event,
        Announcement,
        NewsArticle,
        Resource,
        GalleryItem,
        ContactMessage,
        AuditLog,
        SiteSetting,
        EventRegistration
    )

    admin = Admin(
        app,
        name="HUDÀ Admin",
        index_view=AdminHomeView(name="Dashboard"),
        theme=Bootstrap4Theme(swatch="flatly")
    )

    # Register admin database models
    admin_models = [
        (User, "Users"),
        (MemberProfile, "Member profiles"),
        (Executive, "Executives"),
        (Event, "Events"),
        (EventRegistration, "Event registrations"),
        (Announcement, "Announcements"),
        (NewsArticle, "News articles"),
        (Resource, "Resources"),
        (GalleryItem, "Gallery"),
        (ContactMessage, "Contact messages"),
        (AuditLog, "Audit logs"),
        (SiteSetting, "Site settings")
    ]

    for model, label in admin_models:
        admin.add_view(
            SecureModelView(
                model,
                db.session,
                name=label
            )
        )

    # Health check endpoint
    @app.get("/health")
    def health():
        return {"status": "ok"}, 200

    # Make site name available to templates
    @app.context_processor
    def inject_site():
        return {
            "site_name": app.config["SITE_NAME"]
        }

    # Create administrator command
    @app.cli.command("create-admin")
    @click.option("--name", prompt="Full name")
    @click.option("--email", prompt="Email")
    @click.password_option()
    def create_admin(name, email, password):

        email = email.strip().lower()

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:
            click.echo(
                "An account with that email already exists."
            )
            return

        user = User(
            full_name=name.strip(),
            email=email,
            role="admin",
            is_verified=True
        )

        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        click.echo(
            f"Administrator created: {email}"
        )

    # Initialize database tables command
    @app.cli.command("init-db")
    def init_db():

        db.create_all()

        click.echo(
            "Database tables created successfully."
        )

    return app
