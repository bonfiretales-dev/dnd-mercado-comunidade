"""Wiki: referencia do mundo. Materiais (com filtro tier/elemento) + Encantamentos.

Mostra os 163 materiais (materia-prima) numa tabela filtravel e os encantamentos
como pre-visualizacao (placeholder ate a Fase G). O catalogo de itens (FTS5) fica
para uma aba futura.
"""
from flask import Blueprint, render_template
from flask_login import login_required

from app.models import Material, Element, Enchantment
from app.services import enchant_data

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

    # magia-assinatura por elemento + efeitos defensivos por tier (conteudo curado)
    element_spells = []
    for name in elements:
        sp = enchant_data.spell_for(name)
        element_spells.append({"element": name,
                               "spell": sp[0] if sp else None,
                               "desc": sp[1] if sp else None})
    defensive = [{"tier": t, "name": d[0], "desc": d[1]}
                 for t in (1, 2, 3) for d in (enchant_data.defensive_for(t),) if d]

    # municao/flecha "Matadora de": elemento do material -> tipos de criatura que o lote mata
    # (+1d6/+2d6/+3d6 do DANO DA ARMA, so contra aquele tipo). Inverte CREATURE_SLAYER (tipo->elem).
    by_element = {}
    for tipo, el in enchant_data.CREATURE_SLAYER.items():
        by_element.setdefault(el, []).append(tipo)
    slayers = sorted(({"element": el, "types": sorted(ts)} for el, ts in by_element.items()),
                     key=lambda x: x["element"])

    return render_template(
        "wiki.html",
        materials=materials,
        elements=elements,
        sources=sources,
        enchantments=enchantments,
        element_spells=element_spells,
        defensive=defensive,
        slayers=slayers,
        tiers=[1, 2, 3, 4, 5, 6],
    )
