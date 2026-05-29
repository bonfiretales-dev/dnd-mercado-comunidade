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
from app.services import inventory, naming, enchant_rules


class JobError(Exception):
    """Erro de validacao de job, com mensagem amigavel em PT p/ flash."""


def active_job(character_id):
    return Job.query.filter_by(character_id=character_id, status="ativo").first()


def _ensure_idle(character_id):
    if active_job(character_id):
        raise JobError("Voce ja tem um trabalho em andamento. Espere ele terminar.")


# Quantidade coletada por (tier, rank), transcrita de Crafting.xlsx > "Extracao de Recursos".
# rank 1..6 = Ametista..Diamante (vem do nivel do personagem). Ametista=20 e o piso de qualquer
# tier; ranks maiores rendem mais e destravam tiers altos. T6 (Lendario) extrapolado do T5.
COLLECT_QTY = {
    1: {1: 20, 2: 32, 3: 52, 4: 64, 5: 80, 6: 96},
    2: {1: 20, 3: 32, 4: 40, 5: 50, 6: 60},
    3: {1: 20, 4: 24, 5: 30, 6: 36},
    4: {1: 20, 5: 25, 6: 30},
    5: {1: 20, 6: 24},
    6: {1: 20, 6: 24},  # extrapolado
}
RANK_NAMES = {1: "Ametista", 2: "Topazio", 3: "Esmeralda", 4: "Ambar", 5: "Rubi", 6: "Diamante"}


def rank_from_level(level):
    """Rank de coleta (1=Ametista .. 6=Diamante) pelo nivel do personagem.

    Faixas alinhadas ao 'um slot de profissao a cada 5 niveis' (ajustaveis).
    """
    level = level or 1
    for threshold, rank in ((20, 6), (17, 5), (13, 4), (9, 3), (5, 2)):
        if level >= threshold:
            return rank
    return 1


def collection_yield(material, character=None):
    """Quantos itens uma coleta rende, pela tabela da planilha: qty(tier, rank).

    Rank vem do nivel (Ametista..Diamante). Celulas vazias usam o melhor rank
    definido <= o seu (rendimento nao-decrescente; piso 20 = Ametista). E o "vem de monte".
    """
    tier = material.tier or 1
    rank = rank_from_level(character.level if character else 1)
    row = COLLECT_QTY.get(tier, COLLECT_QTY[1])
    qty = 20
    for r in range(1, rank + 1):
        if r in row:
            qty = row[r]
    return qty


def start_collection(character, material, profession):
    """Inicia um job de coleta de `material`. Levanta JobError se invalido."""
    _ensure_idle(character.id)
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
    # vestiveis do Coureiro (kinds novos)
    "mascara": "Mascara", "chapeu": "Chapeu", "luvas": "Luvas",
    "botas": "Botas", "cinto": "Cinto", "bracadeira": "Bracadeira",
    # tecidos do Alfaiate (kinds novos)
    "capa": "Capa", "asas": "Asas", "manto": "Manto", "roupa": "Roupa",
    "tabardo": "Tabardo", "carta": "Carta", "simbolo": "Simbolo",
}

# Fontes que um artesao NAO pode usar (denylist por profissao). O Alfaiate costura tecido/
# couro/organico — nao trabalha metal/minerio do Minerador.
FORBIDDEN_SOURCES = {"alfaiate": {"minerador"}}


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
                 expected_source=None, forbidden_sources=None):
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
    if mat is None or mat.role != role:
        raise JobError(f"Material invalido para o papel '{role}'.")
    if expected_source and mat.source_profession != expected_source:
        raise JobError(
            f"'{mat.name}' vem de {mat.source_profession or '?'}, mas esta receita exige "
            f"material de {expected_source} no papel '{role}' (ex.: o Ferreiro usa metal, "
            f"nao espolios do Cacador).")
    if forbidden_sources and mat.source_profession in forbidden_sources:
        raise JobError(
            f"'{mat.name}' vem do {(mat.source_profession or '?').title()}, fonte que esta "
            f"profissao nao utiliza (ex.: o Alfaiate nao trabalha metal do Minerador).")
    if mat.tier != tier:
        raise JobError(f"'{mat.name}' e tier {mat.tier}, mas a forja e tier {tier}.")
    have = inventory.get_quantity(character_id, mat.id)
    if have < needed:
        raise JobError(
            f"Faltam materiais: '{mat.name}' ({role} tier {tier}) — "
            f"voce tem {have}, precisa de {needed}.")
    return mat


def start_forge(character, base_template, tier, profession,
                neutral_id=None, specific_id=None, reagent_id=None):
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

    # valida e reserva os materiais escolhidos por papel (contagem + FONTE vem da receita)
    forbidden = FORBIDDEN_SOURCES.get(profession.key)   # denylist da profissao (ex.: alfaiate)
    chosen = {}
    for role, material_id, qty, expected in (
        ("neutro", neutral_id, recipe.neutral_qty, recipe.neutral_material),
        ("especifico", specific_id, recipe.specific_qty, recipe.specific_material),
        ("reagente", reagent_id, recipe.reagent_qty, recipe.reagent_material),
    ):
        if qty and qty > 0:
            src = expected.source_profession if expected else None
            chosen[role] = (_pick_chosen(character.id, role, material_id, tier, qty, src, forbidden), qty)

    cost = recipe.insumos_cost or 0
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
    element_id = naming.forge_element_id(neutral_mat, specific_mat, reagent_mat)

    seconds = Config.stage_seconds()
    now = utcnow()
    job = Job(
        character_id=character.id, profession_id=profession.id, job_type="forjar",
        recipe_id=recipe.id,
        inputs_json=json.dumps({
            "base_template_id": base_template.id, "tier": tier,
            "family": recipe.family, "result_name": result_name,
            "sale_value": recipe.sale_value or 0,
            "element_id": element_id,
            "neutral_material_id": neutral_mat.id if neutral_mat else None,
            "specific_material_id": specific_mat.id if specific_mat else None,
            "reagent_material_id": reagent_mat.id if reagent_mat else None,
            "consume": consume,
        }),
        label=f"Forjando {result_name} (tier {tier})",
        started_at=now, ends_at=now + timedelta(seconds=seconds),
        status="ativo", debug=Config.DEBUG_TIMER,
    )
    db.session.add(job)
    db.session.commit()
    return job


def _complete_forge(job):
    data = json.loads(job.inputs_json or "{}")
    base = db.session.get(BaseTemplate, data.get("base_template_id"))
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
        status="cru", crafted_by=job.character_id,
    )
    db.session.add(item)
    db.session.flush()
    job.status = "concluido"
    job.output_ref = item.id
    return f"Forja concluida: {item.name_generated} esta no seu inventario (Manufaturados)."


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
    if item.status != "cru":
        raise JobError("So da para encantar um item cru (forjado e ainda nao encantado).")
    kind = item.base_type or "arma"
    tier = item.tier or 1
    elements = _item_elements(item)

    errs = enchant_rules.validate(choices, kind, tier, attunement, elements)
    if errs:
        raise JobError(errs[0])

    insumos, sale_value = enchant_rules.enchant_cost(tier)
    if character.gold < insumos:
        raise JobError(f"Gold insuficiente: encantar custa {insumos}, voce tem {character.gold}.")
    character.gold -= insumos

    bonus, defensive = enchant_rules.parse_slot1(choices.get("slot1"))
    s2 = enchant_rules.parse_slot2(choices.get("slot2"))
    spell_el, spell_circle = enchant_rules.parse_spell(choices.get("spell"))
    # elemento 'principal' p/ o adjetivo do nome: magia > resistencia > dano > 1o do array
    name_element = (spell_el or s2["resist_element"] or s2["dice_element"]
                    or (elements[0] if elements else None))
    norm = {
        "bonus": bonus, "defensive": defensive,
        "dice": s2["dice"], "dice_element": s2["dice_element"],
        "resist": s2["resist"], "resist_element": s2["resist_element"],
        "evasion": s2["evasion"],
        "spell_element": spell_el, "spell_circle": spell_circle,
        "elements": elements,
    }
    result_name, ench_id, name_el_id = _enchant_name(item, bonus, name_element)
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
    if item is None or item.status != "cru" or item.owner_character_id != job.character_id:
        job.status = "concluido"
        return "Encantamento cancelado: o item nao esta mais disponivel."
    c = data.get("choices", {})
    item.status = "encantado"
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
        "elements": c.get("elements", []),
        "attunement": bool(data.get("attunement")),
        "points": data.get("points", 0),
        "flavor": data.get("flavor", ""),
    })
    job.status = "concluido"
    job.output_ref = item.id
    return f"Encantamento concluido: {item.name_generated} esta no seu inventario (Encantados)."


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
