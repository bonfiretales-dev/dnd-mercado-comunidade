"""Maquina de estados dos jobs (coletar / forjar / encantar).

Regra do servidor: 1 job ativo por personagem. `ends_at` e gravado no inicio;
a conclusao e verificada on-read e pelo endpoint /api/jobs/check (polling do JS).
DEBUG_TIMER define 60s vs 7 dias por etapa.
"""
import json
from datetime import timedelta

from config import Config
from app.extensions import db
from app.models import (
    Job, Material, Recipe, Item, BaseTemplate, CharacterInventory, Enchantment,
    Element, utcnow,
)
from app.services import inventory, naming, enchant_rules, enchant_data, scribe, crafting


class JobError(Exception):
    """Erro de validacao de job, com mensagem amigavel em PT p/ flash."""


def active_job(character_id):
    return Job.query.filter_by(character_id=character_id, status="ativo").first()


def _ensure_idle(character_id):
    if active_job(character_id):
        raise JobError("Voce ja tem um trabalho em andamento. Espere ele terminar.")


# Quantidade coletada por (tier, rank), transcrita de Crafting.xlsx > "Extracao de Recursos".
# DIAGONAL: o tier T so e coletavel a partir do rank T (rank R = nivel do personagem; rende mais
# em ranks maiores). 5 tiers (sem comum/T6). O rank 6 (Diamante, nivel 21) so aumenta o rendimento.
COLLECT_QTY = {
    1: {1: 20, 2: 32, 3: 52, 4: 64, 5: 80, 6: 96},
    2: {2: 20, 3: 32, 4: 40, 5: 50, 6: 60},
    3: {3: 20, 4: 24, 5: 30, 6: 36},
    4: {4: 20, 5: 25, 6: 30},
    5: {5: 20, 6: 24},
}
RANK_NAMES = {1: "Ametista", 2: "Topazio", 3: "Esmeralda", 4: "Ambar", 5: "Rubi", 6: "Diamante"}
# Nivel minimo de cada gema/rank (faixas do usuario). rank R libera coletar ate o tier R.
RANK_MIN_LEVEL = {1: 5, 2: 9, 3: 13, 4: 17, 5: 20, 6: 21}


def rank_from_level(level):
    """Rank de coleta (1=Ametista 5-8 .. 6=Diamante 21+) pelo nivel. 0 abaixo do nivel 5
    (sem profissao = sem coleta). Diamante (rank 6) so aumenta o rendimento (nao ha tier 6)."""
    level = level or 1
    rank = 0
    for r, minlvl in RANK_MIN_LEVEL.items():
        if level >= minlvl:
            rank = r
    return rank


def collection_yield(material, character=None):
    """Quantos itens uma coleta rende: qty(tier, rank) da planilha ('vem de monte').
    0 se o rank < tier (a trava ja barra antes; aqui o piso e 0, nao 20)."""
    tier = material.tier or 1
    rank = rank_from_level(character.level if character else 1)
    row = COLLECT_QTY.get(tier, {})
    qty = 0
    for r in range(1, rank + 1):
        if r in row:
            qty = row[r]
    return qty


def collect_tier_block(character, profession, tier):
    """None se o personagem pode coletar um material deste tier; senao a razao (PT) do bloqueio.
    Dois portoes (regra do usuario): NIVEL (rank>=tier, gema) E SCORE (atributo+proficiencia >=
    threshold da tabela de desconto). Sem desconto na coleta — so a trava."""
    rank = rank_from_level(character.level)
    if rank < tier:
        return (f"Requer rank {RANK_NAMES.get(tier, '?')} (nivel {RANK_MIN_LEVEL.get(tier, '?')}+) — "
                f"voce e {RANK_NAMES.get(rank, 'sem rank')} (nivel {character.level}).")
    score = crafting.craft_score(character, profession)
    if not crafting.tier_unlocked(score, tier):
        return (f"Requer {crafting.TIER_THRESHOLD.get(tier, 0)} de atributo+proficiencia "
                f"(voce tem {score}).")
    return None


def collect_unlocked_tiers(character, profession):
    """Tiers 1-5 que o personagem pode coletar (nivel + score), p/ a UI."""
    return [t for t in (1, 2, 3, 4, 5) if collect_tier_block(character, profession, t) is None]


def start_collection(character, material, profession):
    """Inicia um job de coleta de `material`. Levanta JobError se invalido (inclui a trava de tier)."""
    _ensure_idle(character.id)
    block = collect_tier_block(character, profession, material.tier or 1)
    if block:
        raise JobError(f"Nao da p/ coletar {material.name} (T{material.tier or 1}): {block}")
    qty = collection_yield(material, character)
    seconds = Config.stage_seconds()
    now = utcnow()
    job = Job(
        character_id=character.id, profession_id=profession.id, job_type="coletar",
        inputs_json=json.dumps({"material_id": material.id, "quantity": qty}),
        label=f"Coletando {qty}x {material.name}",
        started_at=now, ends_at=now + timedelta(seconds=seconds),
        status="ativo", debug=Config.DEBUG_TIMER,
    )
    db.session.add(job)
    db.session.commit()
    return job


def _complete_collection(job):
    data = json.loads(job.inputs_json or "{}")
    material_id, qty = data.get("material_id"), data.get("quantity", 0)
    inventory.add_quantity(job.character_id, material_id, qty)
    mat = db.session.get(Material, material_id)
    job.status = "concluido"
    job.output_ref = material_id
    return f"Coleta concluida: +{qty}x {mat.name if mat else 'material'} no inventario."


# ------------------------------- FORJAR ------------------------------- #
_KIND_TO_BASE_TYPE = {
    "arma": "Arma", "armadura": "Armadura", "escudo": "Escudo",
    # vestiveis metalicos do Ferreiro (kinds novos)
    "elmo": "Elmo", "manoplas": "Manoplas",
    # vestiveis do Coureiro (kinds novos)
    "mascara": "Mascara", "chapeu": "Chapeu", "luvas": "Luvas",
    "botas": "Botas", "cinto": "Cinto", "bracadeira": "Bracadeira",
    # tecidos do Alfaiate (kinds novos)
    "capa": "Capa", "asas": "Asas", "manto": "Manto", "roupa": "Roupa",
    "tabardo": "Tabardo", "carta": "Carta", "simbolo": "Simbolo",
    # joias e focos do Joalheiro (kinds novos)
    "cajado": "Cajado", "varinha": "Varinha", "colar": "Colar", "broche": "Broche",
    "brinco": "Brinco", "lente": "Lente", "oculos": "Oculos", "tiara": "Tiara",
    "anel": "Anel", "corrente": "Corrente",
    # foco do Escultor (kind novo)
    "druidico": "Druidico",
    # consumiveis do Inventor (kinds novos)
    "bomba": "Bomba", "municao": "Municao", "granada": "Granada",
    # consumivel do Escultor (flecha) — igual a municao (lote, sem dano de area proprio)
    "flecha": "Flecha",
    # pocao do Alquimista (1 kind, varias bases gateadas por elemento)
    "pocao": "Pocao",
    # pergaminho do Escriba (1 base; circulo/escola/magia escolhidos na forja)
    "pergaminho": "Pergaminho",
}

# Kinds CONSUMIVEIS: o item forjado fica status='consumivel' e em lote (Item.quantity).
CONSUMABLE_KINDS = {"bomba", "municao", "granada", "flecha", "pocao", "pergaminho"}

# Fontes que um artesao NAO pode usar (denylist por profissao): Alfaiate (tecido/couro),
# Escultor (madeira/osso) e Alquimista (botanica/essencias) nao usam Minerador; Inventor
# (polvora/mecanismo) nao usa Cacador. Joalheiro usa tudo.
FORBIDDEN_SOURCES = {"alfaiate": {"minerador"}, "escultor": {"minerador"},
                     "inventor": {"cacador"}, "alquimista": {"minerador"}}

# Fontes EXTRA aceitas por uma profissao ALEM da fonte da receita, por papel. O Ferreiro forja a
# lamina de METAL (minerador), mas usa MADEIRA (lenhador) no cabo/parte elemental (especifico) —
# por isso uma espada pode levar um componente de madeira (ex.: Carvalho do Trovao = Eletrico).
EXTRA_SOURCES = {"ferreiro": {"especifico": {"lenhador"}}}

# Pocoes do Alquimista: cada base EXIGE os elementos abaixo entre os materiais da mistura.
# Logica vital: Radiante cura os VIVOS; Necrotico cura os MORTOS-VIVOS (energia nefasta restaura
# os mortos); a Filosofal (ambos) cura QUALQUER criatura. O 1o da lista vira o elemento
# "principal" da pocao (tag/flavor). Validado em start_forge.
POTION_REQUIREMENTS = {
    "Pocao de Cura Menor":      ["Radiante"],
    "Pocao de Energia Nefasta": ["Necrotico"],
    "Pocao Filosofal":          ["Radiante", "Necrotico"],
}


def _find_forge_recipe(base_type, tier, family="Neutra", profession_id=None):
    """Receita representativa (qty split + custos) p/ um tipo de base e tier.

    O split e os custos sao iguais entre familias, entao a familia 'Neutra' serve
    como referencia economica; o elemento do item vem do material usado, nao daqui.
    Quando `profession_id` e dado, restringe as receitas DAQUELA profissao — cada
    artesao so forja as suas bases (Ferreiro hoje; Joalheiro/Alfaiate/... depois).
    """
    q = Recipe.query.filter_by(base_type=base_type, tier=tier)
    if profession_id is not None:
        q = q.filter_by(profession_id=profession_id)
    return q.filter_by(family=family).first() or q.first()


def _pick_chosen(character_id, role, material_id, tier, needed,
                 expected_source=None, forbidden_sources=None, ignore_role=False, extra_sources=None):
    """Valida o material ESCOLHIDO pelo jogador p/ um papel e exige `needed` dele.

    Diferente da coleta automatica antiga (maior pilha): aqui o jogador decide
    *qual* ferro/madeira/erva usar, entao conferimos papel + tier + saldo da
    contagem cheia (8/6/6). Duas barreiras de fonte:
      - `expected_source` (allowlist): a fonte que a receita exige p/ o papel — ex.: o
        Ferreiro NAO forja com ossos/couro do Cacador (metal != espolio de caca).
      - `forbidden_sources` (denylist): fontes que a profissao nunca usa — ex.: o Alfaiate
        nao usa metal/minerio do Minerador.
    Devolve o Material; levanta JobError com a causa.
    """
    if not material_id:
        raise JobError(f"Escolha um material do tipo '{role}' (tier {tier}).")
    mat = db.session.get(Material, material_id)
    if mat is None:
        raise JobError(f"Material invalido para o papel '{role}'.")
    if not ignore_role and mat.role != role:   # pergaminho: componentes sao por elemento, qualquer papel
        raise JobError(f"Material invalido para o papel '{role}'.")
    if expected_source:
        allowed = {expected_source} | (extra_sources or set())
        if mat.source_profession not in allowed:
            raise JobError(
                f"'{mat.name}' vem de {mat.source_profession or '?'}, mas o papel '{role}' aceita "
                f"material de {' ou '.join(sorted(allowed))} (ex.: o Ferreiro usa metal e madeira, "
                f"nao espolios do Cacador).")
    if forbidden_sources and mat.source_profession in forbidden_sources:
        raise JobError(
            f"'{mat.name}' vem do {(mat.source_profession or '?').title()}, fonte que esta "
            f"profissao nao utiliza (cada artesao trabalha so com as suas cadeias de material).")
    if mat.tier != tier:
        raise JobError(f"'{mat.name}' e tier {mat.tier}, mas a forja e tier {tier}.")
    have = inventory.get_quantity(character_id, mat.id)
    if have < needed:
        raise JobError(
            f"Faltam materiais: '{mat.name}' ({role} tier {tier}) — "
            f"voce tem {have}, precisa de {needed}.")
    return mat


def _pick_damage_element(kind, damage_element, neutral, specific, reagent):
    """Tipo de dano de bomba/granada escolhido pelo jogador na forja.

    So bomba/granada causam dano de area; municao e insumo da arma (devolve None). O tipo
    escolhido tem de ser 'Fogo' OU o elemento de UM dos 3 materiais escolhidos — senao cai
    para Fogo (padrao). Devolve o element_id correspondente (Fogo por padrao)."""
    if kind not in ("bomba", "granada"):
        return None
    allowed = {"Fogo"}
    for mat in (neutral, specific, reagent):
        if mat and mat.element and (mat.element.name or "").lower() != "normal":
            allowed.add(mat.element.name)
    chosen = damage_element if damage_element in allowed else "Fogo"
    el = Element.query.filter_by(name=chosen).first()
    return el.id if el else None


def start_forge(character, base_template, tier, profession,
                neutral_id=None, specific_id=None, reagent_id=None, damage_element=None,
                scroll_school=None, scroll_spell=None):
    """Inicia a forja de uma base com os materiais ESCOLHIDOS pelo jogador.

    Consome a contagem cheia (8/6/6 arma, 10/5/5 armadura, 9/6/5 escudo) de cada
    material escolhido + gold de insumos, no inicio. O item resultante soma as tags
    (efeito + elemento + afinidade) dos 3 materiais. Levanta JobError se invalido.
    """
    _ensure_idle(character.id)
    base_type = _KIND_TO_BASE_TYPE.get(base_template.kind)
    recipe = _find_forge_recipe(base_type, tier, profession_id=profession.id)
    if recipe is None:
        raise JobError(f"{profession.name} nao tem receita de {base_type} tier {tier}.")

    # Gate por atributo+proficiencia (atributo da profissao). T1 todos; T2+ exige score minimo.
    # Pergaminho usa o tier do COMPONENTE (CIRCLE_MAT_TIER[circulo]).
    score = crafting.craft_score(character, profession)
    eff_tier = crafting.effective_tier(base_template.kind, tier)
    if not crafting.tier_unlocked(score, eff_tier):
        raise JobError(f"{profession.name} tier {eff_tier} exige atributo+proficiencia >= "
                       f"{crafting.TIER_THRESHOLD[eff_tier]} ({profession.attribute or '?'} + prof). "
                       f"Voce tem {score}.")

    # valida e reserva os materiais escolhidos por papel (contagem + FONTE vem da receita)
    forbidden = FORBIDDEN_SOURCES.get(profession.key)   # denylist da profissao (ex.: alfaiate)
    # Pergaminho: o tier dos COMPONENTES e hardcodado pelo circulo (nao e o circulo). Demais: tier=tier.
    mat_tier = scribe.CIRCLE_MAT_TIER.get(tier, tier) if base_template.kind == "pergaminho" else tier
    chosen = {}
    for role, material_id, qty, expected in (
        ("neutro", neutral_id, recipe.neutral_qty, recipe.neutral_material),
        ("especifico", specific_id, recipe.specific_qty, recipe.specific_material),
        ("reagente", reagent_id, recipe.reagent_qty, recipe.reagent_material),
    ):
        if qty and qty > 0:
            src = expected.source_profession if expected else None
            extra = EXTRA_SOURCES.get(profession.key, {}).get(role, set())
            chosen[role] = (_pick_chosen(character.id, role, material_id, mat_tier, qty, src, forbidden,
                                         ignore_role=(base_template.kind == "pergaminho"),
                                         extra_sources=extra), qty)

    # pocao: a mistura EXIGE certos elementos entre os 3 materiais (gate de receita do Alquimista)
    potion_element_id = None
    if base_template.kind == "pocao":
        required = POTION_REQUIREMENTS.get(base_template.name, [])
        present = {m.element.name for (m, _q) in chosen.values()
                   if m.element and (m.element.name or "").lower() != "normal"}
        falta = [e for e in required if e not in present]
        if falta:
            raise JobError(f"'{base_template.name}' exige {' + '.join(required)} na mistura "
                           f"(falta: {', '.join(falta)}). Escolha materiais desses elementos.")
        if required:
            el = Element.query.filter_by(name=required[0]).first()
            potion_element_id = el.id if el else None

    # pergaminho: portao Energia + elemento-da-escola; valida o circulo (upcast) e a magia escolhida
    scroll_element_id = None
    if base_template.kind == "pergaminho":
        if scroll_school not in scribe.SCHOOL_ELEMENT:
            raise JobError("Escolha uma escola de magia valida.")
        ceiling = scribe.max_scroll_circle(character)
        if tier > ceiling:
            raise JobError(f"Circulo {tier} acima do seu teto ({ceiling}o = maior spell slot"
                           f"{' / Potente' if character.has_potent else ''}).")
        req_el = scribe.SCHOOL_ELEMENT[scroll_school]
        present = {m.element.name for (m, _q) in chosen.values()
                   if m.element and (m.element.name or "").lower() != "normal"}
        falta = [e for e in ("Energia", req_el) if e not in present]
        if falta:
            raise JobError(f"Pergaminho de {scribe.SCHOOL_PT[scroll_school]} exige Energia + "
                           f"{req_el} nos componentes (falta: {', '.join(falta)}).")
        eligible = {nm for _lvl, nm in scribe.scribable_spells(character, scroll_school, tier)}
        if scroll_spell not in eligible:
            raise JobError(f"'{scroll_spell}' nao esta na sua transcricao de "
                           f"{scribe.SCHOOL_PT[scroll_school]} ate o {tier}o circulo.")
        el = Element.query.filter_by(name=req_el).first()
        scroll_element_id = el.id if el else None

    cost = crafting.discounted(recipe.insumos_cost or 0, score, eff_tier)   # desconto por atributo+prof
    if character.gold < cost:
        raise JobError(f"Gold insuficiente: forjar custa {cost}, voce tem {character.gold}.")

    # consome materiais + debita gold
    consume = []
    for mat, qty in chosen.values():
        inventory.remove_quantity(character.id, mat.id, qty)
        consume.append({"material_id": mat.id, "quantity": qty})
    character.gold -= cost

    neutral_mat = chosen.get("neutro", (None,))[0]
    specific_mat = chosen.get("especifico", (None,))[0]
    reagent_mat = chosen.get("reagente", (None,))[0]
    result_name = naming.build_item_name(base_template, neutral_mat, specific_mat)
    family_out = recipe.family
    if base_template.kind == "pergaminho":
        # pergaminho: nome = a magia + circulo; 'family' guarda a escola; elemento = o da escola
        result_name = f"Pergaminho de {scroll_spell} ({tier}o circulo)"
        family_out = scribe.SCHOOL_PT[scroll_school]
        element_id = scroll_element_id
    elif base_template.kind == "pocao":
        element_id = potion_element_id   # elemento principal da pocao (Radiante/Necrotico)
    elif base_template.kind in CONSUMABLE_KINDS:
        # bomba/granada: o JOGADOR escolhe o tipo de dano entre os elementos dos materiais
        # escolhidos (ou Fogo padrao). Municao nao tem dano de area -> fica Normal/None.
        element_id = _pick_damage_element(base_template.kind, damage_element,
                                          neutral_mat, specific_mat, reagent_mat)
    else:
        element_id = naming.forge_element_id(neutral_mat, specific_mat, reagent_mat)
    out_qty = recipe.output_quantity or 1   # consumiveis saem em lote (municao=20)

    seconds = Config.stage_seconds()
    now = utcnow()
    job = Job(
        character_id=character.id, profession_id=profession.id, job_type="forjar",
        recipe_id=recipe.id,
        inputs_json=json.dumps({
            "base_template_id": base_template.id, "tier": tier,
            "family": family_out, "result_name": result_name,
            "scroll_school": scroll_school, "scroll_spell": scroll_spell,
            "sale_value": recipe.sale_value or 0,
            "element_id": element_id, "quantity": out_qty,
            "neutral_material_id": neutral_mat.id if neutral_mat else None,
            "specific_material_id": specific_mat.id if specific_mat else None,
            "reagent_material_id": reagent_mat.id if reagent_mat else None,
            "consume": consume,
        }),
        label=(f"Forjando {out_qty}x {result_name} (tier {tier})" if out_qty > 1
               else f"Forjando {result_name} (tier {tier})"),
        started_at=now, ends_at=now + timedelta(seconds=seconds),
        status="ativo", debug=Config.DEBUG_TIMER,
    )
    db.session.add(job)
    db.session.commit()
    return job


def _complete_forge(job):
    data = json.loads(job.inputs_json or "{}")
    base = db.session.get(BaseTemplate, data.get("base_template_id"))
    kind = base.kind if base else None
    is_consumable = kind in CONSUMABLE_KINDS
    item = Item(
        owner_character_id=job.character_id,
        name_generated=data.get("result_name") or (base.name if base else "Item forjado"),
        base_template_id=base.id if base else None,
        base_type=base.kind if base else None,
        tier=data.get("tier"), family=data.get("family"),
        element_id=data.get("element_id"),
        neutral_material_id=data.get("neutral_material_id"),
        specific_material_id=data.get("specific_material_id"),
        reagent_material_id=data.get("reagent_material_id"),
        gold_value=data.get("sale_value", 0),
        quantity=data.get("quantity", 1),
        status="consumivel" if is_consumable else "cru", crafted_by=job.character_id,
    )
    db.session.add(item)
    db.session.flush()
    job.status = "concluido"
    job.output_ref = item.id
    section = "Consumiveis" if is_consumable else "Manufaturados"
    qty = item.quantity or 1
    tag = f"{qty}x {item.name_generated}" if qty > 1 else item.name_generated
    return f"Forja concluida: {tag} esta no seu inventario ({section})."


# ------------------------------- ENCANTAR ------------------------------- #
def _item_elements(item):
    """Elementos NAO-Normais que entraram nos materiais do item (o jogador escolhe 1)."""
    out = []
    for m in (item.neutral_material, item.specific_material, item.reagent_material):
        nm = m.element.name if (m and m.element) else None
        if nm and nm.lower() != "normal" and nm not in out:
            out.append(nm)
    return out


def _enchant_name(item, bonus, name_element):
    """Nome do encantado: nome forjado + 2o adjetivo (do elemento 'principal' do encanto) +
    sufixo de bonus. name_element = elemento que ditou o efeito principal (magia > resist/dano
    > 1o do array). Devolve (nome, enchantment_id, element_id_do_encanto)."""
    ench = None
    if name_element:
        el = Element.query.filter_by(name=name_element).first()
        if el:
            ench = Enchantment.query.filter_by(element_id=el.id).first()
    name = naming.build_item_name(item.base_template, item.neutral_material,
                                  item.specific_material, ench)
    if bonus:
        name += f" +{bonus}"
    return name, (ench.id if ench else None), (ench.element_id if ench else None)


def start_enchant(character, item, choices, attunement, profession):
    """Encanta um item CRU. O item EXPOE todos os seus elementos (array); cada slot escolhe um
    efeito ligado a um deles, independentemente. Consome o item + insumos gold.

    `choices`: {slot1, slot2, spell}. Levanta JobError se invalido.
    """
    _ensure_idle(character.id)
    if item is None or item.owner_character_id != character.id:
        raise JobError("Esse item nao e seu.")
    kind = item.base_type or "arma"
    is_ammo = kind in enchant_rules.AMMO_KINDS
    if is_ammo:   # municao/flecha: encanta o LOTE (consumivel) que ainda nao tem encanto
        if item.status != "consumivel" or item.enchant_json:
            raise JobError("So da para encantar um lote de municao/flecha ainda sem encanto.")
        if (item.quantity or 0) < 40:
            raise JobError("Encanta no minimo 40 por vez (o lote de uma forja).")
    elif item.status != "cru":
        raise JobError("So da para encantar um item cru (forjado e ainda nao encantado).")
    tier = item.tier or 1
    # Gate por atributo+proficiencia do encantador (Int) — mesma regra da forja.
    etier = max(1, min(tier, 6))
    score = crafting.craft_score(character, profession)
    if not crafting.tier_unlocked(score, etier):
        raise JobError(f"Encantar tier {etier} exige atributo+proficiencia >= "
                       f"{crafting.TIER_THRESHOLD[etier]} ({profession.attribute or '?'} + prof). "
                       f"Voce tem {score}.")
    elements = _item_elements(item)

    errs = enchant_rules.validate(choices, kind, tier, attunement, elements)
    if errs:
        raise JobError(errs[0])

    # municao/flecha: "Matadora de <tipo>" -> +1d6 do elemento do tipo, SO contra aquele tipo
    # (dano base = o da arma). O tipo so libera se a municao tem material desse elemento.
    slayer = (choices.get("slayer") or "").strip() if is_ammo else ""
    slayer_el = enchant_data.CREATURE_SLAYER.get(slayer) if slayer else None
    if slayer and (not slayer_el or slayer_el not in elements):
        raise JobError(f"'Matadora de {slayer}' exige a municao forjada com material de "
                       f"{slayer_el or '?'}.")
    if is_ammo and not enchant_rules.parse_slot1(choices.get("slot1"))[0] and not slayer:
        raise JobError("Escolha um bonus (+1/+2/+3) ou uma 'Matadora de ...' para a municao.")
    # dados da matadora: +1d6/+2d6/+3d6 por tier (mesma progressao do +1/+2/+3), do DANO DA ARMA
    slayer_dice = enchant_rules.AMMO_MAX_BONUS[max(1, min(5, tier or 1))] if slayer else 0

    insumos, sale_value = enchant_rules.enchant_cost(tier)
    if is_ammo:
        # municao/flecha: VENDA padrao (igual arma); a diferenca do valor do lote (vs arma crua)
        # sai do INSUMO -> mesmo custo total e mesmo lucro do encanto de arma (regra de 3).
        tt = max(1, min(6, tier or 1))
        insumos = max(0, sale_value - enchant_rules.ENCHANT_PROFIT[tt] - (item.gold_value or 0))
    insumos = crafting.discounted(insumos, score, etier)   # desconto por atributo+proficiencia
    if character.gold < insumos:
        raise JobError(f"Gold insuficiente: encantar custa {insumos}, voce tem {character.gold}.")
    character.gold -= insumos

    bonus, defensive = enchant_rules.parse_slot1(choices.get("slot1"))
    s2 = enchant_rules.parse_slot2(choices.get("slot2"))
    spell_el, spell_circle = enchant_rules.parse_spell(choices.get("spell"))
    # Adjetivo do nome: numa ARMA o DANO elemental define a lamina (espada de raio = dano de raio).
    # Fora isso (vestiveis), magia > resistencia > dano > 1o do array. Municao/flecha nao ganham
    # adjetivo elemental (o tipo vem da "Matadora de", nao de um encanto).
    if is_ammo:
        name_element = None
    elif (kind == "arma" or kind in enchant_rules.FOCUS_KINDS) and s2["dice_element"]:
        name_element = s2["dice_element"]                 # arma/foco: o dano elemental nomeia a peca
    else:
        name_element = (spell_el or s2["resist_element"] or s2["dice_element"]
                        or (elements[0] if elements else None))
    norm = {
        "kind": kind,
        "bonus": bonus, "defensive": defensive,
        "dice": s2["dice"], "dice_element": s2["dice_element"],
        "resist": s2["resist"], "resist_element": s2["resist_element"],
        "evasion": s2["evasion"],
        "spell_element": spell_el, "spell_circle": spell_circle,
        "slayer": slayer or None, "slayer_element": slayer_el, "slayer_dice": slayer_dice,
        "elements": elements,
    }
    result_name, ench_id, name_el_id = _enchant_name(item, bonus, name_element)
    if slayer:
        result_name = f"{result_name} Matadora de {slayer}"
    flavor = naming.enchant_flavor(norm)
    points = enchant_rules.points_of(choices, kind)

    seconds = Config.stage_seconds()
    now = utcnow()
    job = Job(
        character_id=character.id, profession_id=profession.id, job_type="encantar",
        inputs_json=json.dumps({
            "item_id": item.id, "choices": norm, "attunement": bool(attunement),
            "points": points, "sale_value": sale_value, "result_name": result_name,
            "enchantment_id": ench_id, "name_element_id": name_el_id, "flavor": flavor,
        }),
        label=f"Encantando {result_name}",
        started_at=now, ends_at=now + timedelta(seconds=seconds),
        status="ativo", debug=Config.DEBUG_TIMER,
    )
    db.session.add(job)
    db.session.commit()
    return job


def _complete_enchant(job):
    data = json.loads(job.inputs_json or "{}")
    item = db.session.get(Item, data.get("item_id"))
    is_ammo = item is not None and item.base_type in enchant_rules.AMMO_KINDS
    expected = "consumivel" if is_ammo else "cru"
    if item is None or item.status != expected or item.owner_character_id != job.character_id:
        job.status = "concluido"
        return "Encantamento cancelado: o item nao esta mais disponivel."
    c = data.get("choices", {})
    item.status = "consumivel" if is_ammo else "encantado"   # municao/flecha continuam consumivel (lote)
    item.enchantment_id = data.get("enchantment_id")
    if data.get("name_element_id"):
        item.element_id = data.get("name_element_id")   # elemento 'principal' p/ o adjetivo
    item.enchant_level = int(c.get("bonus") or 0)
    item.gold_value = data.get("sale_value", item.gold_value)
    item.name_generated = data.get("result_name") or item.name_generated
    item.enchant_json = json.dumps({
        "bonus": int(c.get("bonus") or 0),
        "defensive": c.get("defensive"),
        "dice": int(c.get("dice") or 0), "dice_element": c.get("dice_element"),
        "resist": bool(c.get("resist")), "resist_element": c.get("resist_element"),
        "evasion": bool(c.get("evasion")),
        "spell_element": c.get("spell_element"), "spell_circle": c.get("spell_circle"),
        "slayer": c.get("slayer"), "slayer_element": c.get("slayer_element"),
        "slayer_dice": int(c.get("slayer_dice") or 0),
        "elements": c.get("elements", []),
        "attunement": bool(data.get("attunement")),
        "points": data.get("points", 0),
        "flavor": data.get("flavor", ""),
    })
    job.status = "concluido"
    job.output_ref = item.id
    secao = "Consumiveis" if is_ammo else "Encantados"
    return f"Encantamento concluido: {item.name_generated} esta no seu inventario ({secao})."


_DISPATCH = {
    "coletar":  _complete_collection,
    "forjar":   _complete_forge,
    "encantar": _complete_enchant,
}


def complete_job(job):
    """Executa o efeito de conclusao do job conforme seu tipo. Devolve mensagem."""
    handler = _DISPATCH.get(job.job_type)
    if handler is None:
        raise JobError(f"Tipo de job desconhecido: {job.job_type}")
    msg = handler(job)
    db.session.commit()
    return msg


def check_and_complete(character_id):
    """Se houver job ativo e pronto, conclui. Devolve dict para a UI/JSON."""
    job = active_job(character_id)
    if job is None:
        return {"completed": False, "active": False, "message": "Nenhum trabalho ativo."}
    if not job.is_ready:
        return {"completed": False, "active": True, "seconds_left": job.seconds_left(),
                "message": job.label or "Trabalho em andamento."}
    message = complete_job(job)
    return {"completed": True, "active": False, "message": message}
