from flask import Blueprint, render_template
from flask_login import current_user

from app.extensions import db
from app.models import Character, Job

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    active_job = None
    if current_user.is_authenticated and current_user.active_character_id:
        active_job = (
            db.session.query(Job)
            .filter_by(character_id=current_user.active_character_id, status="ativo")
            .first()
        )
    return render_template("index.html", active_job=active_job)
