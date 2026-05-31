from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Character, Profession, CharacterProfession, Material
from app.services import inventory, spellcasting, dragonmarks, scribe

bp = Blueprint("settings", __name__)

# Os 6 atributos (coluna -> rotulo); usados no painel debug de Atributos & Proficiencia.
ATTR_LABELS = [("forca", "Forca"), ("destreza", "Destreza"), ("constituicao", "Constituicao"),
               ("inteligencia", "Inteligencia"), ("sabedoria", "Sabedoria"), ("carisma", "Carisma")]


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

    # Multiclasse (debug do Escriba): linhas do formulario (1 por classe, prefilled) +
    # o "array por classe" ja calculado (circulo de cada classe, separado).
    current_classes = {c.get("class"): c for c in (active.classes if active else [])}
    class_rows = []
    for key in spellcasting.CLASS_ORDER:
        cur = current_classes.get(key, {})
        class_rows.append({
            "key": key,
            "label": spellcasting.LABELS[key],
            "levels": cur.get("levels", 0) or 0,
            "arcane": bool(cur.get("arcane")),
            "has_arcane": key in spellcasting.ARCANE_CLASSES,
            "base_type": spellcasting.TYPE_LABEL[spellcasting.BASE_CASTER[key]],
        })
    casting = spellcasting.breakdown(active.classes) if active else []
    # Maior spell slot geral: soma multiclasse do D&D (sem Warlock e sem marca).
    # Warlock/Mistico fica separado (Pact Magic), so anotado p/ depois.
    overall_slot = spellcasting.overall_spell_slot(active.classes) if active else 0
    pact_slot = spellcasting.warlock_pact_slot(active.classes) if active else 0

    # Marca Draconica (EFA): opcoes do seletor + marca/Potente atuais (p/ o form).
    mark_options = [{"key": k, "name": dragonmarks.MARKS[k]["name"]} for k in dragonmarks.MARK_ORDER]
    current_mark = active.mark if active else None
    has_potent = bool(active.has_potent) if active else False
    # Lista de transcricao do Escriba, SEPARADA por fonte (classe / subclasse arcana / marca).
    transcribe = scribe.transcribe_list(active) if active else []

    # Atributos (1-10) + proficiencia (1-6) — variaveis hardcodadas (debug) p/ mecanica futura.
    attr_rows = [{"key": k, "label": lbl, "value": getattr(active, k)} for k, lbl in ATTR_LABELS] \
        if active else []
    proficiencia = active.proficiencia if active else 1

    return render_template(
        "settings.html",
        characters=characters,
        professions=professions,
        active=active,
        slots=profession_slots(active) if active else 0,
        class_rows=class_rows,
        casting=casting,
        total_class_levels=spellcasting.total_levels(active.classes) if active else 0,
        max_class_levels=spellcasting.MAX_TOTAL_LEVELS,
        overall_slot=overall_slot,
        pact_slot=pact_slot,
        mark_options=mark_options,
        current_mark=current_mark,
        has_potent=has_potent,
        transcribe=transcribe,
        attr_rows=attr_rows,
        proficiencia=proficiencia,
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


@bp.route("/configuracoes/debug/gold", methods=["POST"])
@login_required
def debug_grant_gold():
    # Ferramenta de teste: +90.000 de gold no personagem ativo (p/ testar mercado/forja/encanto).
    if not current_app.config["DEBUG_TIMER"]:
        flash("Disponivel apenas em modo debug.", "warning")
        return redirect(url_for("settings.index"))
    if not current_user.active_character_id:
        flash("Selecione um personagem ativo.", "danger")
        return redirect(url_for("settings.index"))
    char = db.session.get(Character, current_user.active_character_id)
    char.gold = (char.gold or 0) + 90_000
    db.session.commit()
    flash(f"+90.000 de gold para {char.name} (agora {char.gold}) (debug).", "info")
    return redirect(url_for("settings.index"))


@bp.route("/configuracoes/classes", methods=["POST"])
@login_required
def set_classes():
    """Debug do Escriba: grava o multiclasse do personagem ativo (1 nivel por classe, soma <= 20).
    Cada classe vira {class, levels[, arcane]} no classes_json; o circulo sai do spellcasting."""
    if not current_user.active_character_id:
        flash("Selecione um personagem ativo.", "danger")
        return redirect(url_for("settings.index"))
    char = db.session.get(Character, current_user.active_character_id)

    rows = []
    for key in spellcasting.CLASS_ORDER:
        lv = request.form.get(f"lv_{key}", type=int) or 0
        if lv <= 0:
            continue
        row = {"class": key, "levels": max(1, min(lv, spellcasting.MAX_TOTAL_LEVELS))}
        if key in spellcasting.ARCANE_CLASSES:
            row["arcane"] = bool(request.form.get(f"arc_{key}"))
        rows.append(row)

    total = sum(r["levels"] for r in rows)
    if total > spellcasting.MAX_TOTAL_LEVELS:
        flash(f"Soma dos niveis = {total} (maximo {spellcasting.MAX_TOTAL_LEVELS}). Nada salvo.", "danger")
        return redirect(url_for("settings.index"))

    # Marca Draconica: 1 so (radio). Vazio/desconhecido => sem marca.
    mark = request.form.get("mark") or ""
    char.mark = mark if mark in dragonmarks.MARKS else None
    char.has_potent = bool(request.form.get("has_potent"))   # Talento Potente Dragonmark

    char.classes = rows
    db.session.commit()

    bits = []
    if rows:
        casters = [c for c in spellcasting.breakdown(rows) if c["circle"] > 0]
        bits.append(", ".join(f"{c['label']} {c['circle']}o circ." for c in casters) or "nenhuma conjura")
    if char.mark:
        bits.append(f"Marca: {dragonmarks.label(char.mark)} (+{len(dragonmarks.mark_spells(char.mark))} magias)")
    flash(f"Salvo ({total}/{spellcasting.MAX_TOTAL_LEVELS} niveis). " + " | ".join(bits) if bits
          else "Classes do personagem limpas.", "success" if bits else "info")
    return redirect(url_for("settings.index"))


@bp.route("/configuracoes/atributos", methods=["POST"])
@login_required
def set_attributes():
    """Debug: grava os 6 atributos (clamp 1-10) + proficiencia (clamp 1-6) do personagem ativo.
    So as variaveis; nada as consome ainda (mecanica de craft escalado vem depois)."""
    if not current_user.active_character_id:
        flash("Selecione um personagem ativo.", "danger")
        return redirect(url_for("settings.index"))
    char = db.session.get(Character, current_user.active_character_id)
    for key, _label in ATTR_LABELS:
        v = request.form.get(key, type=int)
        if v is not None:
            setattr(char, key, max(1, min(v, 10)))     # atributo 1-10
    p = request.form.get("proficiencia", type=int)
    if p is not None:
        char.proficiencia = max(1, min(p, 6))          # proficiencia 1-6
    db.session.commit()
    resumo = ", ".join(f"{lbl} {getattr(char, k)}" for k, lbl in ATTR_LABELS)
    flash(f"Atributos salvos: {resumo} | Proficiencia {char.proficiencia}.", "success")
    return redirect(url_for("settings.index"))


@bp.route("/configuracoes/profissao/expertise", methods=["POST"])
@login_required
def toggle_expertise():
    """Liga/desliga a Expertise de uma profissao do personagem ativo (dobra a proficiencia no score)."""
    if not current_user.active_character_id:
        flash("Selecione um personagem ativo.", "danger")
        return redirect(url_for("settings.index"))
    char = db.session.get(Character, current_user.active_character_id)
    cp = CharacterProfession.query.filter_by(
        character_id=char.id, profession_id=request.form.get("profession_id", type=int)).first()
    if cp:
        cp.expertise = bool(request.form.get("expertise"))
        db.session.commit()
        flash(f"Expertise {'ligada' if cp.expertise else 'desligada'} em {cp.profession.name}.", "info")
    return redirect(url_for("settings.index"))
