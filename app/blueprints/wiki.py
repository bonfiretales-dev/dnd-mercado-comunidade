"""Wiki: referencia do mundo. Materiais (com filtro tier/elemento) + Encantamentos.

Mostra os 163 materiais (materia-prima) numa tabela filtravel e os encantamentos
como pre-visualizacao (placeholder ate a Fase G). O catalogo de itens (FTS5) fica
para uma aba futura.
"""
from flask import Blueprint, render_template
from flask_login import login_required

from app.models import Material, Element, Enchantment, BaseTemplate, Recipe, Profession
from app.services import enchant_data, timers, scribe, enchant_rules

bp = Blueprint("wiki", __name__)

# fonte de coleta -> profissao que coleta (4 profissoes de coleta)
SOURCE_LABEL = {
    "minerador": "Minerador", "lenhador": "Lenhador", "herbalista": "Herbalista",
    "cacador": "Cacador", "alquimista": "Alquimia",
}


def _effect(material):
    """Efeito legivel do material (weapon_effect, caindo p/ armor_effect). '' se vazio."""
    for raw in (material.weapon_effect, material.armor_effect):
        raw = (raw or "").strip()
        if len(raw) > 1 and raw.upper() not in ("N/A", "NA"):
            return raw
    return ""


def _conta_max_itens():
    """A CONTA: por tier, o build de MAIOR custo (<= teto SEM atun) de cada tipo
    (arma/armadura/escudo/cajado). Computado dos custos + caps + teto -> sempre em sincronia."""
    er, ed = enchant_rules, enchant_data
    A, V, D = er.PT_BONUS_ARMA, er.PT_BONUS_VEST, er.PT_DADO
    RES, EVA, CRIT = er.PT_RESIST, er.PT_EVASION, ed.DEFENSIVE_EFFECTS["crit"]["pts"]

    def best(opts, teto):
        d, c = "—", 0
        for desc, cost in opts:
            if teto >= cost > c:
                d, c = desc, cost
        return {"desc": d, "custo": c}

    def wb(t, mag):            # arma / cajado: bonus (fisico/magico) + dado
        a = er.allowed("arma", t); out = []
        for b in range(0, a["max_bonus"] + 1):
            for n in range(0, a["max_dice"] + 1):
                p = []
                if b: p.append(f"+{b}{' mag' if mag else ''}")
                if n: p.append(f"{n}d6")
                out.append(("/".join(p) or "—", A.get(b, 0) + n * D))
        return out

    def vest(t, esc):          # armadura/escudo: (CA ou crit) + (resist [ou evasao])
        al = er.allowed("escudo" if esc else "armadura", t)
        BT = A if esc else V
        s1 = [("—", 0), ("crit", CRIT)] + [(f"+{b}CA", BT[b]) for b in range(1, al["max_bonus"] + 1)]
        s2 = [("—", 0)] + ([("resist", RES)] if al["resist"] else [])
        if not esc and er.evasion_possible("armadura", t, ["Energia"]):
            s2.append(("evasao", EVA))
        out = []
        for d1, c1 in s1:
            for d2, c2 in s2:
                desc = " + ".join(x for x in (d1, d2) if x != "—") or "—"
                out.append((desc, c1 + c2))
        return out

    rows = []
    for t in (1, 2, 3, 4, 5):
        teto = er.POINTS_CEILING[t][0]
        rows.append({"tier": t, "teto": teto,
                     "arma": best(wb(t, False), teto), "armadura": best(vest(t, False), teto),
                     "escudo": best(vest(t, True), teto), "cajado": best(wb(t, True), teto)})
    return rows


@bp.route("/wiki")
@login_required
def index():
    materials = []
    for m in Material.query.order_by(Material.tier, Material.name).all():
        materials.append({
            "name": m.name,
            "element": m.element.name if m.element else "Normal",
            "tier": m.tier or 0,
            "rarity": m.rarity or "-",
            "source": SOURCE_LABEL.get(m.source_profession, m.source_profession or "-"),
            "role": m.role or "-",
            "affinity": (m.affinity_raw or "").strip(),
            "effect": _effect(m),
            "description": (m.description or "").strip(),
        })
    sources = sorted({mm["source"] for mm in materials})
    elements = [e.name for e in Element.query.order_by(Element.name).all()]
    enchantments = Enchantment.query.order_by(Enchantment.name).all()

    # Magias do encanto por (elemento x circulo): grade nivel x elemento (Wiki). Escolhidas por
    # TEMATICA (combinam com o elemento), das listas de Clerigo/Feiticeiro/Bardo (3 excecoes iconicas:
    # Melf's=Mago, Destructive Wave=Paladino, Moonbeam=Druida). Ordem tematica (nao alfabetica).
    spell_grid = [{"element": el, "spells": sp} for el, sp in enchant_data.ELEMENT_SPELLS.items()]
    spell_circles = [(c, enchant_data.CIRCLE_LABEL[c]) for c in (0, 1, 2, 3, 4, 5)]
    defensive = [{"tier": t, "name": d[0], "desc": d[1]}
                 for t in (1, 2, 3) for d in (enchant_data.defensive_for(t),) if d]

    # Referencia do ENCANTO por tier (das regras de enchant_rules): tetos de bonus/dado/circulo
    # por ARMA e por ARMADURA + custos em pontos. Resposta direta p/ "que encantos cada um aceita".
    def _caps(kind):
        rows = []
        for t in (1, 2, 3, 4, 5):
            a = enchant_rules.allowed(kind, t)
            rows.append({"tier": t, "bonus": a["max_bonus"], "dice": a["max_dice"],
                         "circle": a["max_circle"], "resist": a["resist"]})
        return rows
    enchant_weapon = _caps("arma")
    enchant_armor = _caps("armadura")
    enchant_shield = _caps("escudo")   # igual a armadura, mas a CA chega 1 tier antes (+1/+1/+2/+3/+3)
    enchant_costs = {
        "b_arma": enchant_rules.PT_BONUS_ARMA, "b_vest": enchant_rules.PT_BONUS_VEST,
        "dado": enchant_rules.PT_DADO, "resist": enchant_rules.PT_RESIST,
        "evasion": enchant_rules.PT_EVASION, "spell": enchant_rules.PT_SPELL,
        "attune": enchant_rules.PT_ATTUNE,
        "crit_tier": enchant_data.DEFENSIVE_EFFECTS["crit"]["tier"],
        "evasion_tier": enchant_data.SLOT2_SPECIAL["Energia"]["tier"],
    }
    enchant_ceiling = [{"tier": t, "sem": enchant_rules.POINTS_CEILING[t][0],
                        "com": enchant_rules.POINTS_CEILING[t][1]} for t in (1, 2, 3, 4, 5)]
    enchant_focus = _caps("cajado")        # foco = como arma; slot 1 = bonus MAGICO (+ataque/CD)
    enchant_conta = _conta_max_itens()     # A CONTA: item maximo de cada tipo por tier (comp + custo)
    enchant_pesos = [
        ("Bonus de arma / foco", "+1 = 3 · +2 = 10 · +3 = 20"),
        ("Bonus de CA (armadura)", "+1 = 6 · +2 = 20 · +3 = 24"),
        ("Bonus de CA (escudo)", "+1 = 3 · +2 = 10 · +3 = 20"),
        ("1 dado elemental (1d6)", str(enchant_rules.PT_DADO)),
        ("Resistencia / Evasao de magia", f"{enchant_rules.PT_RESIST} / {enchant_rules.PT_EVASION}"),
        ("Imunidade a critico", str(enchant_data.DEFENSIVE_EFFECTS["crit"]["pts"])),
        ("Magia (truque .. 5o circulo)", " · ".join(str(enchant_rules.PT_SPELL[c]) for c in range(6))),
        ("Atunamento (slot)", "+25% no teto"),
    ]

    # municao/flecha "Matadora de": elemento do material -> tipos de criatura que o lote mata
    # (+1d6/+2d6/+3d6 do DANO DA ARMA, so contra aquele tipo). Inverte CREATURE_SLAYER (tipo->elem).
    by_element = {}
    for tipo, el in enchant_data.CREATURE_SLAYER.items():
        by_element.setdefault(el, []).append(tipo)
    slayers = sorted(({"element": el, "types": sorted(ts)} for el, ts in by_element.items()),
                     key=lambda x: x["element"])

    # Pocoes do Alquimista: cada base EXIGE elementos especificos nos materiais da mistura
    # (timers.POTION_REQUIREMENTS); o efeito vai em base.properties.
    potions = [{"name": b.name,
                "elements": timers.POTION_REQUIREMENTS.get(b.name, []),
                "effect": (b.properties or "").strip()}
               for b in BaseTemplate.query.filter_by(kind="pocao").order_by(BaseTemplate.id).all()]

    # Escriba: receitas de escola (Energia + elemento) + economia por circulo (das receitas no DB).
    schools = [{"school": scribe.SCHOOL_PT[s], "element": el} for s, el in scribe.SCHOOL_ELEMENT.items()]
    escriba_prof = Profession.query.filter_by(key="escriba").first()
    escriba_econ = []
    if escriba_prof:
        for r in (Recipe.query.filter_by(profession_id=escriba_prof.id)
                  .order_by(Recipe.tier).all()):
            escriba_econ.append({"circulo": r.tier, "produz": r.output_quantity,
                                 "custo": (r.materials_cost or 0) + (r.insumos_cost or 0),  # total = mat+insumo
                                 "gold": r.insumos_cost, "venda": r.sale_value,
                                 "mat_tier": scribe.CIRCLE_MAT_TIER.get(r.tier)})

    return render_template(
        "wiki.html",
        materials=materials,
        elements=elements,
        sources=sources,
        enchantments=enchantments,
        spell_grid=spell_grid,
        spell_circles=spell_circles,
        defensive=defensive,
        slayers=slayers,
        potions=potions,
        schools=schools,
        escriba_econ=escriba_econ,
        enchant_weapon=enchant_weapon,
        enchant_armor=enchant_armor,
        enchant_shield=enchant_shield,
        enchant_focus=enchant_focus,
        enchant_conta=enchant_conta,
        enchant_pesos=enchant_pesos,
        enchant_costs=enchant_costs,
        enchant_ceiling=enchant_ceiling,
        tiers=[1, 2, 3, 4, 5],
    )
