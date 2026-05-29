from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Character, Profession, CharacterProfession, Material
from app.services import inventory

bp = Blueprint("settings", __name__)


def profession_slots(character):
    """Regra do servidor: 1 slot de profissao a cada 5 niveis (minimo 1)."""
    return 1 + character.level // 5


@bp.route("/configuracoes")
@login_required
def index():
    characters = (
        Character.query.filter_by(user_id=current_user.id)
        .order_by(Character.created_at)
        .all()
    )
    professions = Profession.query.order_by(Profession.category, Profession.name).all()
    active = None
    if current_user.active_character_id:
        active = db.session.get(Character, current_user.active_character_id)
    return render_template(
        "settings.html",
        characters=characters,
        professions=professions,
        active=active,
        slots=profession_slots(active) if active else 0,
    )


@bp.route("/configuracoes/personagem/criar", methods=["POST"])
@login_required
def create_character():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Informe um nome para o personagem.", "danger")
        return redirect(url_for("settings.index"))

    char = Character(
        user_id=current_user.id,
        name=name,
        gold=current_app.config["STARTING_GOLD"],
    )
    db.session.add(char)
    db.session.commit()

    # primeiro personagem vira o ativo automaticamente
    if not current_user.active_character_id:
        current_user.active_character_id = char.id
        db.session.commit()

    flash(f"Personagem \"{name}\" criado com {char.gold} gold.", "success")
    return redirect(url_for("settings.index"))


@bp.route("/configuracoes/personagem/<int:char_id>/ativar", methods=["POST"])
@login_required
def switch_character(char_id):
    char = db.session.get(Character, char_id)
    if not char or char.user_id != current_user.id:
        flash("Personagem invalido.", "danger")
    else:
        current_user.active_character_id = char.id
        db.session.commit()
        flash(f"Personagem ativo agora e \"{char.name}\".", "success")
    return redirect(url_for("settings.index"))


@bp.route("/configuracoes/profissao/aprender", methods=["POST"])
@login_required
def learn_profession():
    if not current_user.active_character_id:
        flash("Selecione um personagem ativo primeiro.", "danger")
        return redirect(url_for("settings.index"))

    char = db.session.get(Character, current_user.active_character_id)
    prof_id = request.form.get("profession_id", type=int)
    prof = db.session.get(Profession, prof_id) if prof_id else None
    if not prof:
        flash("Profissao invalida.", "danger")
        return redirect(url_for("settings.index"))

    already = CharacterProfession.query.filter_by(
        character_id=char.id, profession_id=prof.id
    ).first()
    if already:
        flash("Esse personagem ja conhece essa profissao.", "warning")
        return redirect(url_for("settings.index"))

    learned = CharacterProfession.query.filter_by(character_id=char.id).count()
    if learned >= profession_slots(char):
        flash(
            f"Sem slots livres (nivel {char.level} = {profession_slots(char)} slot(s)). "
            "Suba de nivel para liberar mais.",
            "danger",
        )
        return redirect(url_for("settings.index"))

    db.session.add(CharacterProfession(character_id=char.id, profession_id=prof.id))
    db.session.commit()
    flash(f"{char.name} aprendeu {prof.name}.", "success")
    return redirect(url_for("settings.index"))


@bp.route("/configuracoes/personagem/subir-nivel", methods=["POST"])
@login_required
def debug_level_up():
    # Ferramenta de teste: so disponivel em modo debug, para liberar slots de profissao.
    if not current_app.config["DEBUG_TIMER"]:
        flash("Disponivel apenas em modo debug.", "warning")
        return redirect(url_for("settings.index"))
    if not current_user.active_character_id:
        flash("Selecione um personagem ativo.", "danger")
        return redirect(url_for("settings.index"))
    char = db.session.get(Character, current_user.active_character_id)
    char.level += 5
    db.session.commit()
    flash(f"{char.name} subiu para o nivel {char.level} (debug).", "info")
    return redirect(url_for("settings.index"))


@bp.route("/configuracoes/debug/materiais", methods=["POST"])
@login_required
def debug_grant_materials():
    # Ferramenta de teste: da 20 de CADA material do jogo ao personagem ativo,
    # para experimentar combinacoes de forja sem precisar coletar tudo.
    if not current_app.config["DEBUG_TIMER"]:
        flash("Disponivel apenas em modo debug.", "warning")
        return redirect(url_for("settings.index"))
    if not current_user.active_character_id:
        flash("Selecione um personagem ativo.", "danger")
        return redirect(url_for("settings.index"))
    char = db.session.get(Character, current_user.active_character_id)
    materials = Material.query.all()
    for mat in materials:
        inventory.add_quantity(char.id, mat.id, 20)
    db.session.commit()
    flash(f"+20 de cada material ({len(materials)} tipos) no inventario de {char.name} (debug).", "info")
    return redirect(url_for("settings.index"))
