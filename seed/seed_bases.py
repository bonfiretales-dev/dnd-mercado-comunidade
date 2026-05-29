"""Popula `BaseTemplate` — o catalogo de bases forjaveis (camada de flavor).

Fontes:
  (a) armas de `armas bonfire.html` via seed.parse_weapons (firearms excluidas);
  (b) armaduras + escudo do D&D 5.5 (2024), curadas a mao (a tabela de armaduras
      nao esta no HTML de armas).

Idempotente: pula qualquer base cujo `name` ja exista. Rode depois do seed de
dominio (que recria o schema):
    python -m seed.seed_bases
ou automaticamente no final de `python -m seed`.
"""
from app import create_app
from app.extensions import db
from app.models import BaseTemplate
from seed.parse_weapons import parse_weapons

SOURCE = "D&D 5.5 2024"

# --------------------------------------------------------------------------- #
#  Armaduras + Escudo do D&D 5.5 (2024). Campos:                              #
#  (name, gender, category, armor_class, str_req, stealth_disadv, price)      #
#  CA: "11 + Des" (leve, Des total) / "12 + Des (max 2)" (media) / "16" fixa  #
# --------------------------------------------------------------------------- #
ARMORS = [
    # Leve — soma a Destreza inteira; sem requisito de Forca
    ("Armadura Acolchoada",  "f", "leve",   "11 + Des",          0, True,  "5 PO"),
    ("Armadura de Couro",    "f", "leve",   "11 + Des",          0, False, "10 PO"),
    ("Couro Batido",         "m", "leve",   "12 + Des",          0, False, "45 PO"),
    # Media — soma a Destreza ate +2
    ("Gibao de Peles",       "m", "media",  "12 + Des (max 2)",  0, False, "10 PO"),
    ("Camisao de Malha",     "m", "media",  "13 + Des (max 2)",  0, False, "50 PO"),
    ("Brunea",               "f", "media",  "14 + Des (max 2)",  0, True,  "50 PO"),
    ("Peitoral",             "m", "media",  "14 + Des (max 2)",  0, False, "400 PO"),
    ("Meia-Armadura",        "f", "media",  "15 + Des (max 2)",  0, True,  "750 PO"),
    # Pesada — CA fixa; requisito de Forca; desvantagem em Furtividade
    ("Cota de Aneis",        "f", "pesada", "14",               0, True,  "30 PO"),
    ("Cota de Malha",        "f", "pesada", "16",               13, True,  "75 PO"),
    ("Laminas",              "f", "pesada", "17",               15, True,  "200 PO"),
    ("Placas",               "f", "pesada", "18",               15, True,  "1500 PO"),
]
SHIELD = ("Escudo", "m", "escudo", "+2", 0, False, "10 PO")

# craft_key = lista (CSV) de artesaos que forjam a base. COMPARTILHADO: arcos, chicote, mangual,
# armaduras leve/media e escudo ficam no Ferreiro (metal) E no Coureiro (couro/madeira) — o
# source-block separa os materiais. Vestiveis novos = so Coureiro; pesada/metal = so Ferreiro.
COUREIRO_WEAPONS = {"Arco Curto", "Arco Longo", "Arco Gigante", "Chicote", "Mangual (Flail)"}

# Vestiveis de couro do Coureiro (kinds NOVOS). (kind, nome, genero, slot de corpo)
LEATHER_WEARABLES = [
    ("mascara",    "Mascara",     "f", "Rosto"),
    ("chapeu",     "Chapeu",      "m", "Cabeca"),
    ("luvas",      "Luvas",       "f", "Maos"),
    ("botas",      "Botas",       "f", "Pes"),
    ("cinto",      "Cinto",       "m", "Cintura"),
    ("bracadeira", "Bracadeiras", "f", "Bracos"),
]
# Esses 3 sao COMPARTILHADOS com o Alfaiate (couro do Coureiro OU tecido do Alfaiate).
ALFAIATE_SHARED = {"mascara", "chapeu", "luvas"}

# Bases de TECIDO do Alfaiate (kinds NOVOS). (kind, nome, genero, slot)
CLOTH_BASES = [
    ("capa",    "Capa",            "f", "Costas"),
    ("asas",    "Asas",            "f", "Costas"),
    ("manto",   "Manto",           "m", "Costas"),
    ("roupa",   "Roupa",           "f", "Peitoral"),
    ("tabardo", "Tabardo",         "m", "Peitoral"),
    ("carta",   "Carta",           "f", "Foco"),
    ("simbolo", "Simbolo Sagrado", "m", "Foco"),
]


def _add_weapon_bases(existing):
    n = 0
    for w in parse_weapons():
        if w["name"] in existing:
            continue
        db.session.add(BaseTemplate(
            kind="arma", slot="Empunhadura",
            craft_key="ferreiro,coureiro" if w["name"] in COUREIRO_WEAPONS else "ferreiro",
            name=w["name"], name_clean=w["name_clean"], gender=w["gender"],
            category=w["category"], damage=w["damage"], damage_type=w["damage_type"],
            properties=w["properties"], masteries=w["masteries"],
            price=w["price"], source=w["source"],
        ))
        existing.add(w["name"])
        n += 1
    return n


def _add_armor_bases(existing):
    n = 0
    rows = ARMORS + [SHIELD]
    for name, gender, category, ac, str_req, stealth, price in rows:
        if name in existing:
            continue
        kind = "escudo" if category == "escudo" else "armadura"
        slot = "Empunhadura" if kind == "escudo" else "Peitoral"
        # Compartilhado: armaduras leve/media + escudo ficam no Ferreiro (metal) E no Coureiro
        # (couro/madeira) — duplicados, o source-block separa os materiais. Pesada so do Ferreiro.
        craft_key = "ferreiro" if category == "pesada" else "ferreiro,coureiro"
        db.session.add(BaseTemplate(
            kind=kind, slot=slot, craft_key=craft_key, name=name, name_clean=name, gender=gender,
            category=category, armor_class=ac, str_req=str_req,
            stealth_disadv=stealth, properties="", masteries="",
            price=price, source=SOURCE,
        ))
        existing.add(name)
        n += 1
    return n


def _add_leather_wearables(existing):
    """Vestiveis de couro do Coureiro — kinds NOVOS (mascara/chapeu/luvas/botas/cinto/bracadeira).

    Slot de corpo e so classificacao/filtro (sem mecanica de equipar). craft_key=coureiro.
    """
    n = 0
    for kind, name, gender, slot in LEATHER_WEARABLES:
        if name in existing:
            continue
        # compartilhados (chapeu/luvas/mascara) tambem sao do Alfaiate (couro OU tecido)
        ck = "coureiro,alfaiate" if kind in ALFAIATE_SHARED else "coureiro"
        db.session.add(BaseTemplate(
            kind=kind, slot=slot, craft_key=ck,
            name=name, name_clean=name, gender=gender, category="vestivel",
            armor_class="", properties="", masteries="", price="", source="Coureiro",
        ))
        existing.add(name)
        n += 1
    return n


def _add_cloth_bases(existing):
    """Bases de tecido do Alfaiate — kinds NOVOS (capa/asas/manto/roupa/tabardo/carta/simbolo)."""
    n = 0
    for kind, name, gender, slot in CLOTH_BASES:
        if name in existing:
            continue
        db.session.add(BaseTemplate(
            kind=kind, slot=slot, craft_key="alfaiate",
            name=name, name_clean=name, gender=gender, category="vestivel",
            armor_class="", properties="", masteries="", price="", source="Alfaiate",
        ))
        existing.add(name)
        n += 1
    return n


def run(verbose=True):
    app = create_app()
    with app.app_context():
        existing = {b.name for b in BaseTemplate.query.all()}
        n_weapons = _add_weapon_bases(existing)
        n_armors = _add_armor_bases(existing)
        n_wear = _add_leather_wearables(existing)
        n_cloth = _add_cloth_bases(existing)
        db.session.commit()
        if verbose:
            total = BaseTemplate.query.count()
            print("Bases forjaveis (BaseTemplate):")
            print(f"  armas criadas    : {n_weapons}")
            print(f"  armaduras/escudo : {n_armors}")
            print(f"  vestiveis couro  : {n_wear}")
            print(f"  bases de tecido  : {n_cloth}")
            print(f"  total no catalogo: {total}")
    return n_weapons + n_armors + n_wear + n_cloth


if __name__ == "__main__":
    run()
