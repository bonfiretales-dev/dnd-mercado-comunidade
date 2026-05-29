"""Trabalhar: hub de profissoes + pagina exclusiva por profissao + jobs."""
from flask import (
    Blueprint, render_template, redirect, url_for, flash, request, jsonify, abort,
)
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Character, Profession, Material, CharacterProfession, CharacterInventory
from app.services import timers

bp = Blueprint("work", __name__)


def _active_character():
    """Devolve o personagem ativo ou None."""
    if not current_user.active_character_id:
        return None
    return db.session.get(Character, current_user.active_character_id)


def _has_profession(character, profession):
    return CharacterProfession.query.filter_by(
        character_id=character.id, profession_id=profession.id).first() is not None


@bp.route("/trabalhar")
@login_required
def hub():
    char = _active_character()
    if char is None:
        flash("Crie e selecione um personagem ativo primeiro.", "warning")
        return redirect(url_for("settings.index"))
    learned = [cp.profession for cp in char.professions]
    job = timers.active_job(char.id)
    return render_template("work/hub.html", char=char, professions=learned, active_job=job)


@bp.route("/profissao/<key>")
@login_required
def profession(key):
    char = _active_character()
    if char is None:
        flash("Crie e selecione um personagem ativo primeiro.", "warning")
        return redirect(url_for("settings.index"))
    prof = Profession.query.filter_by(key=key).first()
    if prof is None:
        abort(404)

    learned = _has_profession(char, prof)
    job = timers.active_job(char.id)

    # materiais coletaveis desta profissao (apenas profissoes de coleta)
    materials = []
    if prof.category == "coleta":
        materials = (Material.query
                     .filter_by(source_profession=prof.key)
                     .order_by(Material.tier, Material.name).all())

    # inventario relevante (materiais cuja fonte e esta profissao)
    inv_rows = (db.session.query(CharacterInventory, Material)
                .join(Material, CharacterInventory.material_id == Material.id)
                .filter(CharacterInventory.character_id == char.id,
                        Material.source_profession == prof.key)
                .all())
    inventory = [(m.name, ci.quantity, m.rarity) for ci, m in inv_rows]

    return render_template(
        "work/profession.html", char=char, prof=prof, learned=learned,
        materials=materials, inventory=inventory, active_job=job,
    )


@bp.route("/profissao/<key>/coletar", methods=["POST"])
@login_required
def coletar(key):
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    prof = Profession.query.filter_by(key=key, category="coleta").first()
    if prof is None:
        abort(404)
    if not _has_profession(char, prof):
        flash(f"Voce precisa aprender {prof.name} nas Configuracoes antes de coletar.", "warning")
        return redirect(url_for("work.profession", key=key))

    material_id = request.form.get("material_id", type=int)
    material = db.session.get(Material, material_id) if material_id else None
    if material is None or material.source_profession != prof.key:
        flash("Material invalido para esta profissao.", "error")
        return redirect(url_for("work.profession", key=key))

    try:
        job = timers.start_collection(char, material, prof)
    except timers.JobError as e:
        flash(str(e), "warning")
        return redirect(url_for("work.profession", key=key))

    flash(job.label + " — expedicao iniciada.", "success")
    return redirect(url_for("work.profession", key=key))


@bp.route("/api/jobs/check", methods=["POST"])
@login_required
def api_jobs_check():
    char = _active_character()
    if char is None:
        return jsonify({"completed": False, "active": False, "message": "Sem personagem ativo."})
    result = timers.check_and_complete(char.id)
    return jsonify(result)
