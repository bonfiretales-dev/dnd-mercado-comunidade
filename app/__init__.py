from flask import Flask
from flask_login import current_user

from config import Config
from app.extensions import db, login_manager


def create_app(config_class=Config):
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    # importa modelos para registro no metadata do SQLAlchemy
    from app import models  # noqa: F401
    from app.models import User, Character

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # blueprints (registrados conforme as fases sao construidas)
    from app.blueprints.main import bp as main_bp
    app.register_blueprint(main_bp)
    from app.blueprints.auth import bp as auth_bp
    app.register_blueprint(auth_bp)
    from app.blueprints.settings import bp as settings_bp
    app.register_blueprint(settings_bp)
    from app.blueprints.work import bp as work_bp
    app.register_blueprint(work_bp)
    from app.blueprints.inventory import bp as inventory_bp
    app.register_blueprint(inventory_bp)
    from app.blueprints.market import bp as market_bp
    app.register_blueprint(market_bp)
    from app.blueprints.bank import bp as bank_bp
    app.register_blueprint(bank_bp)
    from app.blueprints.wiki import bp as wiki_bp
    app.register_blueprint(wiki_bp)

    # disponibiliza personagem ativo + gold em todos os templates
    @app.context_processor
    def inject_active_character():
        char = None
        if current_user.is_authenticated and current_user.active_character_id:
            char = db.session.get(Character, current_user.active_character_id)
        return {"active_character": char, "debug_timer": app.config["DEBUG_TIMER"]}

    with app.app_context():
        db.create_all()

    return app
