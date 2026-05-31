"""Trabalhar: hub de profissoes + pagina exclusiva por profissao + jobs."""
from flask import (
    Blueprint, render_template, redirect, url_for, flash, request, jsonify, abort,
)
from flask_login import login_required, current_user

from sqlalchemy import func

from app.extensions import db
from app.models import (
    Character, Profession, Material, CharacterProfession, CharacterInventory,
    BaseTemplate, Recipe, Item, MarketListing, Element,
)
from app.services import timers, enchant_rules, enchant_data, scribe, crafting

# regra dos 20 por tipo de base (neutro/especifico/reagente) — so p/ o indicador
FORGE_SPLIT = {"arma": (8, 6, 6), "armadura": (10, 5, 5), "escudo": (9, 6, 5),
               "mascara": (4, 2, 2), "chapeu": (4, 2, 2), "luvas": (4, 2, 2),
               "botas": (4, 2, 2), "cinto": (4, 2, 2), "bracadeira": (4, 2, 2)}
FORGE_TIERS = [1, 2, 3, 4, 5]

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
    # Gate de tier por atributo+proficiencia (artesao): tiers liberados + desconto por tier.
    craft_score = crafting.craft_score(char, prof)
    unlocked_tiers = crafting.unlocked_tiers(craft_score)
    tier_discounts = {t: crafting.discount_pct(craft_score, t) for t in FORGE_TIERS}

    # materiais coletaveis desta profissao (apenas profissoes de coleta) + trava por tier
    # (nivel/rank + score). collect_blocks[material_id] = None (libera) ou razao do bloqueio.
    materials, collect_blocks = [], {}
    if prof.category == "coleta":
        materials = (Material.query
                     .filter_by(source_profession=prof.key)
                     .order_by(Material.tier, Material.name).all())
        collect_blocks = {m.id: timers.collect_tier_block(char, prof, m.tier or 1) for m in materials}

    # bases forjaveis + estoque por (papel, tier) — apenas artesaos
    bases, forge_stock = [], {}
    if prof.category == "artesao":
        # craft_key e uma lista (CSV) de artesaos que forjam a base. Itens compartilhados
        # (armaduras leve/media, escudo, arcos/chicote/mangual) ficam no Ferreiro (metal) E no
        # Coureiro (couro/madeira); o source-block separa os materiais. A economia vem da receita
        # (profissao, kind, tier). Vestiveis novos sao so do Coureiro.
        bases = [b for b in (BaseTemplate.query.filter(BaseTemplate.craft_key.isnot(None))
                 .order_by(BaseTemplate.kind, BaseTemplate.category, BaseTemplate.name).all())
                 if prof.key in (b.craft_key or "").split(",")]
        stock_rows = (db.session.query(Material.role, Material.tier,
                                       func.sum(CharacterInventory.quantity))
                      .join(Material, CharacterInventory.material_id == Material.id)
                      .filter(CharacterInventory.character_id == char.id,
                              CharacterInventory.quantity > 0)
                      .group_by(Material.role, Material.tier).all())
        forge_stock = {(role, tier): int(total) for role, tier, total in stock_rows}

    # itens encantaveis (forjados crus + lotes de municao/flecha sem bonus), nao listados — encantador
    cru_items = []
    if prof.category == "encantamento":
        listed = {r for (r,) in db.session.query(MarketListing.ref_id)
                  .filter_by(listing_type="item", status="ativo").all()}
        owned = (Item.query.filter_by(owner_character_id=char.id)
                 .order_by(Item.created_at.desc()).all())
        cru_items = [it for it in owned if it.id not in listed and (
            it.status == "cru"
            or (it.base_type in enchant_rules.AMMO_KINDS and it.status == "consumivel"
                and not it.enchant_json))]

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
        bases=bases, forge_stock=forge_stock, cru_items=cru_items,
        forge_split=FORGE_SPLIT, forge_tiers=FORGE_TIERS,
        craft_score=craft_score, unlocked_tiers=unlocked_tiers, tier_discounts=tier_discounts,
        collect_blocks=collect_blocks,
        char_rank=timers.RANK_NAMES.get(timers.rank_from_level(char.level), "sem rank"),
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


def _forge_recipe(base_kind, tier, profession_id=None):
    """Receita representativa (contagem 8/6/6 + custos) p/ um tipo de base e tier.

    Com `profession_id`, restringe as receitas daquela profissao (cada artesao forja
    so as suas bases) — assim a etapa de selecao casa com o que start_forge vai aceitar.
    """
    base_type = timers._KIND_TO_BASE_TYPE.get(base_kind)
    q = Recipe.query.filter_by(base_type=base_type, tier=tier)
    if profession_id is not None:
        q = q.filter_by(profession_id=profession_id)
    return q.filter_by(family="Neutra").first() or q.first()


def _owned_by_role(character_id, role, tier, source=None, exclude=None):
    """Materiais que o personagem possui (qtd > 0) de um papel e tier, p/ os dropdowns.

    `source` (allowlist) restringe a uma cadeia — o Ferreiro so ve metais (minerador).
    `exclude` (denylist) tira fontes que a profissao nao usa — o Alfaiate nao ve minerador.
    Devolve lista de (Material, quantidade_possuida) ordenada por nome.
    """
    q = (db.session.query(CharacterInventory, Material)
         .join(Material, CharacterInventory.material_id == Material.id)
         .filter(CharacterInventory.character_id == character_id,
                 CharacterInventory.quantity > 0,
                 Material.role == role, Material.tier == tier))
    if source:
        srcs = {source} if isinstance(source, str) else set(source)
        q = q.filter(Material.source_profession.in_(srcs))
    if exclude:
        q = q.filter(~Material.source_profession.in_(exclude))
    rows = q.order_by(Material.name).all()
    return [(m, ci.quantity) for ci, m in rows]


@bp.route("/profissao/<key>/forjar", methods=["GET"])
@login_required
def forjar_select(key):
    """Etapa 2 da forja: escolher QUAL material (ferro/madeira/erva) usar.

    Recebe base_template_id + tier por query string (vindos do botao da tabela) e
    mostra so os materiais elegiveis (papel + tier) que o personagem possui.
    """
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    prof = Profession.query.filter_by(key=key, category="artesao").first()
    if prof is None:
        abort(404)

    base_id = request.args.get("base_template_id", type=int)
    tier = request.args.get("tier", type=int)
    base = db.session.get(BaseTemplate, base_id) if base_id else None
    if base is None or not tier or tier not in FORGE_TIERS:
        flash("Base ou tier invalido.", "error")
        return redirect(url_for("work.profession", key=key))

    recipe = _forge_recipe(base.kind, tier, prof.id)
    if recipe is None:
        flash(f"{prof.name} nao tem receita para {base.kind} tier {tier}.", "warning")
        return redirect(url_for("work.profession", key=key))

    # gate por atributo+proficiencia (caso o jogador tente um tier travado por URL direta)
    score = crafting.craft_score(char, prof)
    eff = crafting.effective_tier(base.kind, tier)
    if not crafting.tier_unlocked(score, eff):
        flash(f"Tier {eff} travado: requer {prof.attribute} + proficiencia >= "
              f"{crafting.TIER_THRESHOLD[eff]} (voce tem {score}).", "warning")
        return redirect(url_for("work.profession", key=key))

    needs = {"neutro": recipe.neutral_qty or 0,
             "especifico": recipe.specific_qty or 0,
             "reagente": recipe.reagent_qty or 0}
    # fonte que a receita espera por papel — o forge_select so oferece materiais dessa
    # cadeia (Ferreiro = metal/minerador, nao espolios do Cacador).
    src_by_role = {
        "neutro": recipe.neutral_material.source_profession if recipe.neutral_material else None,
        "especifico": recipe.specific_material.source_profession if recipe.specific_material else None,
        "reagente": recipe.reagent_material.source_profession if recipe.reagent_material else None,
    }
    forbidden = timers.FORBIDDEN_SOURCES.get(prof.key)   # denylist (ex.: Alfaiate sem minerador)
    # fontes EXTRA por papel (ex.: Ferreiro tambem usa madeira/lenhador no especifico)
    extra_by_role = timers.EXTRA_SOURCES.get(prof.key, {})
    options = {}
    for role in needs:
        base_src = src_by_role[role]
        srcs = ({base_src} | extra_by_role.get(role, set())) if base_src else None
        options[role] = _owned_by_role(char.id, role, tier, srcs, forbidden)

    return render_template(
        "work/forge_select.html", char=char, prof=prof, base=base, tier=tier,
        needs=needs, options=options, src_by_role=src_by_role,
        insumos_cost=crafting.discounted(recipe.insumos_cost or 0, score, eff),
        base_insumo=recipe.insumos_cost or 0, discount=crafting.discount_pct(score, eff),
        active_job=timers.active_job(char.id), learned=_has_profession(char, prof),
    )


@bp.route("/profissao/<key>/forjar", methods=["POST"])
@login_required
def forjar(key):
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    prof = Profession.query.filter_by(key=key, category="artesao").first()
    if prof is None:
        abort(404)
    if not _has_profession(char, prof):
        flash(f"Voce precisa aprender {prof.name} nas Configuracoes antes de forjar.", "warning")
        return redirect(url_for("work.profession", key=key))

    base_id = request.form.get("base_template_id", type=int)
    tier = request.form.get("tier", type=int)
    base = db.session.get(BaseTemplate, base_id) if base_id else None
    if base is None or not tier or tier not in FORGE_TIERS:
        flash("Base ou tier invalido.", "error")
        return redirect(url_for("work.profession", key=key))

    neutral_id = request.form.get("neutral_id", type=int)
    specific_id = request.form.get("specific_id", type=int)
    reagent_id = request.form.get("reagent_id", type=int)
    damage_element = request.form.get("damage_element")   # bomba/granada: tipo de dano escolhido

    try:
        job = timers.start_forge(char, base, tier, prof,
                                 neutral_id=neutral_id, specific_id=specific_id,
                                 reagent_id=reagent_id, damage_element=damage_element)
    except timers.JobError as e:
        # devolve p/ a pagina de selecao mantendo base+tier, p/ corrigir a escolha
        flash(str(e), "warning")
        return redirect(url_for("work.forjar_select", key=key,
                                base_template_id=base_id, tier=tier))

    flash(job.label + " — forja iniciada.", "success")
    return redirect(url_for("work.profession", key=key))


# ---------------------------------------------------------------- Escriba: pergaminhos
def _escriba_owned(character_id):
    """Materiais do jogador (qtd>0) por (elemento, tier), p/ os componentes do pergaminho.
    {elemento: {tier: [{id,name,qty}]}}."""
    rows = (db.session.query(Material, CharacterInventory.quantity)
            .join(CharacterInventory, CharacterInventory.material_id == Material.id)
            .filter(CharacterInventory.character_id == character_id,
                    CharacterInventory.quantity > 0, Material.element_id.isnot(None)).all())
    owned = {}
    for m, qty in rows:
        el = m.element.name if m.element else "Normal"
        owned.setdefault(el, {}).setdefault(m.tier, []).append(
            {"id": m.id, "name": m.name, "qty": qty})
    return owned


@bp.route("/profissao/escriba/pergaminho", methods=["GET"])
@login_required
def escriba_forge():
    """Forja do Escriba: escolher circulo (<=teto) + escola + magia (da transcricao) + componentes."""
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    prof = Profession.query.filter_by(key="escriba").first()
    if prof is None or not _has_profession(char, prof):
        flash("Voce precisa aprender Escriba nas Configuracoes.", "warning")
        return redirect(url_for("work.profession", key="escriba"))
    base = BaseTemplate.query.filter_by(kind="pergaminho").first()
    ceiling = scribe.max_scroll_circle(char)
    if ceiling < 1:
        flash("Sem spell slot: defina classes conjuradoras (ou uma Marca com Potente) no Config.",
              "warning")
        return redirect(url_for("work.profession", key="escriba"))
    # gate + desconto por atributo+proficiencia (Escriba usa o tier do COMPONENTE por circulo).
    score = crafting.craft_score(char, prof)
    econ = {r.tier: {"produz": r.output_quantity,
                     "custo": crafting.discounted(r.insumos_cost, score,
                                                  crafting.effective_tier("pergaminho", r.tier)),
                     "venda": r.sale_value}
            for r in Recipe.query.filter_by(profession_id=prof.id).all()}
    # so os circulos cujo tier de componente esta liberado pelo score (e <= teto de spell slot)
    circulos = [c for c in range(1, ceiling + 1)
                if crafting.tier_unlocked(score, crafting.effective_tier("pergaminho", c))]
    schools = [{"key": s, "pt": scribe.SCHOOL_PT[s], "element": el}
               for s, el in scribe.SCHOOL_ELEMENT.items()]
    return render_template(
        "work/escriba_forge.html", char=char, prof=prof, base=base, ceiling=ceiling,
        circulos=circulos, schools=schools, econ=econ,
        owned=_escriba_owned(char.id), circle_mat_tier=scribe.CIRCLE_MAT_TIER,
        comp_qty=2, active_job=timers.active_job(char.id),
    )


@bp.route("/profissao/escriba/pergaminho", methods=["POST"])
@login_required
def escriba_forjar():
    char = _active_character()
    prof = Profession.query.filter_by(key="escriba").first()
    if char is None or prof is None or not _has_profession(char, prof):
        flash("Selecione um personagem com a profissao Escriba.", "warning")
        return redirect(url_for("work.profession", key="escriba"))
    base = BaseTemplate.query.filter_by(kind="pergaminho").first()
    circulo = request.form.get("circulo", type=int)
    school = request.form.get("school")
    spell = request.form.get("spell")
    energia_id = request.form.get("energia_id", type=int)
    elemento_id = request.form.get("elemento_id", type=int)
    try:
        job = timers.start_forge(char, base, circulo, prof,
                                 neutral_id=energia_id, specific_id=elemento_id,
                                 scroll_school=school, scroll_spell=spell)
    except timers.JobError as e:
        flash(str(e), "warning")
        return redirect(url_for("work.escriba_forge"))
    flash(job.label + " — pergaminho em producao.", "success")
    return redirect(url_for("work.profession", key="escriba"))


@bp.route("/api/escriba/spells", methods=["GET"])
@login_required
def api_escriba_spells():
    """Magias elegiveis (transcricao do personagem ∩ escola ∩ <=circulo) p/ o dropdown."""
    char = _active_character()
    school = request.args.get("school") or ""
    circulo = request.args.get("circulo", type=int) or 0
    if char is None or school not in scribe.SCHOOL_ELEMENT:
        return jsonify([])
    return jsonify([{"name": n, "level": lvl}
                    for lvl, n in scribe.scribable_spells(char, school, circulo)])


@bp.route("/profissao/<key>/encantar", methods=["GET"])
@login_required
def encantar_select(key):
    """Etapa 2 do encantamento: escolher os efeitos dos 3 slots de um item CRU.

    Recebe item_id por query string. Mostra o que a raridade (tier do item) permite em
    cada slot, com os pontos de cada opcao e o teto (com/sem atunamento).
    """
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    prof = Profession.query.filter_by(key=key, category="encantamento").first()
    if prof is None:
        abort(404)

    item_id = request.args.get("item_id", type=int)
    item = db.session.get(Item, item_id) if item_id else None
    is_ammo = item is not None and item.base_type in enchant_rules.AMMO_KINDS
    valid = item is not None and item.owner_character_id == char.id and (
        (item.status == "consumivel" and not item.enchant_json) if is_ammo
        else item.status == "cru")
    if not valid:
        flash("Item invalido para encantar (item cru, ou lote de municao/flecha sem encanto).", "error")
        return redirect(url_for("work.profession", key=key))

    kind = item.base_type or "arma"
    tier = item.tier or 1
    is_ammo = kind in enchant_rules.AMMO_KINDS   # municao/flecha: so bonus, sem teto de pontos
    elements = timers._item_elements(item)   # array dos elementos (nao-Normal) do item
    # municao/flecha: tipos de criatura "matavel" liberados pelos elementos do material
    slayer_options = enchant_data.slayers_for_elements(elements) if is_ammo else []
    slayer_dice = enchant_rules.AMMO_MAX_BONUS[max(1, min(5, tier))] if is_ammo else 0  # +Nd6 por tier

    # magias REAIS por elemento (circulo -> nome) p/ montar as opcoes do slot 3 (pela escola do
    # elemento: Veneno=Transmutacao, etc.; Clerigo/Feiticeiro/Bardo). {} se o elemento nao tem escola.
    spells = {}
    for el in elements:
        sp = enchant_data.enchant_spells(el)
        if sp:
            spells[el] = sp

    insumos, sale_value = enchant_rules.enchant_cost(tier)
    if is_ammo:   # venda PADRAO (igual arma); a diferenca do valor do lote sai do insumo
        insumos = max(0, sale_value - enchant_rules.ENCHANT_PROFIT[max(1, min(6, tier))] - (item.gold_value or 0))
    # gate + desconto por atributo+proficiencia do encantador (mesma regra da forja)
    enscore = crafting.craft_score(char, prof)
    etier = max(1, min(tier, 6))
    enchant_locked = not crafting.tier_unlocked(enscore, etier)
    base_insumos = insumos
    insumos = crafting.discounted(insumos, enscore, etier)
    enchant_discount = crafting.discount_pct(enscore, etier)
    no_slot, with_slot = enchant_rules.POINTS_CEILING.get(tier, (2, 4))
    allow = enchant_rules.allowed(kind, tier)
    # efeitos defensivos liberados p/ o slot 1 (so armadura/escudo): [(key, dict), ...]
    defensives = [(k, enchant_data.DEFENSIVE_EFFECTS[k]) for k in allow["defensives"]]
    # evasao de magia (slot 2): so armadura, com Energia entre os elementos e tier 4+
    evasion = enchant_data.slot2_special_for("Energia")
    evasion_possible = enchant_rules.evasion_possible(kind, tier, elements)

    return render_template(
        "work/enchant_select.html",
        char=char, prof=prof, item=item, kind=kind, tier=tier, is_ammo=is_ammo,
        focus_kinds=enchant_rules.FOCUS_KINDS,
        elements=elements, spells=spells, slayer_options=slayer_options, slayer_dice=slayer_dice,
        allow=allow, defensives=defensives,
        evasion=evasion, evasion_possible=evasion_possible,
        rarity_name=enchant_rules.RARITY_NAME.get(tier, ""),
        ceiling_no=no_slot, ceiling_slot=with_slot,
        insumos=insumos, sale_value=sale_value,
        base_insumos=base_insumos, enchant_discount=enchant_discount, enchant_locked=enchant_locked,
        circle_label=enchant_data.CIRCLE_LABEL,
        pt_bonus={b: enchant_rules.bonus_points(b, kind) for b in (1, 2, 3)},  # custo ciente do kind (escudo=arma)
        pt_dado=enchant_rules.PT_DADO, pt_resist=enchant_rules.PT_RESIST,
        pt_spell=enchant_rules.PT_SPELL, pt_attune=enchant_rules.PT_ATTUNE,
        active_job=timers.active_job(char.id), learned=_has_profession(char, prof),
    )


@bp.route("/profissao/<key>/encantar", methods=["POST"])
@login_required
def encantar(key):
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    prof = Profession.query.filter_by(key=key, category="encantamento").first()
    if prof is None:
        abort(404)
    if not _has_profession(char, prof):
        flash(f"Voce precisa aprender {prof.name} nas Configuracoes antes de encantar.", "warning")
        return redirect(url_for("work.profession", key=key))

    item_id = request.form.get("item_id", type=int)
    item = db.session.get(Item, item_id) if item_id else None
    is_ammo = item is not None and item.base_type in enchant_rules.AMMO_KINDS
    valid = item is not None and item.owner_character_id == char.id and (
        (item.status == "consumivel" and not item.enchant_json) if is_ammo else item.status == "cru")
    if not valid:
        flash("Item invalido para encantar.", "error")
        return redirect(url_for("work.profession", key=key))

    choices = {
        "slot1": request.form.get("slot1") or "",   # 'b1'/'b2'/'b3' ou chave defensiva
        "slot2": request.form.get("slot2") or "",   # 'd:<El>:<n>' / 'r:<El>' / 'evasion'
        "spell": request.form.get("spell") or "",   # 's:<El>:<circulo>'
        "slayer": request.form.get("slayer") or "",  # municao/flecha: tipo de criatura "matadora de"
    }
    attunement = bool(request.form.get("attunement"))

    try:
        job = timers.start_enchant(char, item, choices, attunement, prof)
    except timers.JobError as e:
        flash(str(e), "warning")
        return redirect(url_for("work.encantar_select", key=key, item_id=item_id))

    flash(job.label + " — encantamento iniciado.", "success")
    return redirect(url_for("work.profession", key=key))


@bp.route("/api/jobs/check", methods=["POST"])
@login_required
def api_jobs_check():
    char = _active_character()
    if char is None:
        return jsonify({"completed": False, "active": False, "message": "Sem personagem ativo."})
    result = timers.check_and_complete(char.id)
    return jsonify(result)
