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
from seed.parse_weapons import parse_weapons, parse_firearms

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

# Vestiveis METALICOS do Ferreiro (kinds NOVOS): elmo (cabeca) e manoplas (maos). (kind, nome, genero, slot)
METAL_WEARABLES = [
    ("elmo",     "Elmo",     "m", "Cabeca"),
    ("manoplas", "Manoplas", "f", "Maos"),
]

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
# Simbolo Sagrado e COMPARTILHADO com o Joalheiro (bordado/tecido vs joia/metal).
JEWELRY_SHARED = {"simbolo"}

# Joias e focos do Joalheiro (kinds NOVOS). (kind, nome, genero, slot)
JEWELRY_BASES = [
    ("cajado",   "Cajado",   "m", "Empunhadura"),
    ("varinha",  "Varinha",  "f", "Empunhadura"),
    ("colar",    "Colar",    "m", "Pescoco"),
    ("broche",   "Broche",   "m", "Peitoral"),
    ("brinco",   "Brinco",   "m", "Orelhas"),
    ("lente",    "Lente",    "f", "Rosto"),
    ("oculos",   "Oculos",   "m", "Rosto"),
    ("tiara",    "Tiara",    "f", "Cabeca"),
    ("anel",     "Anel",     "m", "Dedo"),
    ("corrente", "Corrente", "f", "Pescoco"),
]

# Consumiveis do Inventor (kinds NOVOS). (kind, nome, genero, descricao de area em 'properties')
CONSUMABLE_BASES = [
    ("bomba",   "Bomba de Barril", "f", "Catapultada; explode em raio de 20 pes. Dano 3d6 no T1 "
                                        "(+1d6 por tier); o tipo (Fogo padrao) e escolhido na forja "
                                        "entre os elementos dos materiais."),
    ("municao", "Municao",         "f", "Cartuchos para armas de fogo (40 por forja: 2 sets de 20)."),
    ("granada", "Granada",         "f", "Jogada com acao magica completa; dano em area de 5 pes de "
                                        "raio (10 pes de diametro, 4 quadrados). Dano 3d6 no T1 "
                                        "(+1d6 por tier); o tipo (Fogo padrao) e escolhido na forja "
                                        "entre os elementos dos materiais. CD do teste de resistencia "
                                        "= 8 + proficiencia + Inteligencia ou Destreza de quem a joga."),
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


def _add_metal_wearables(existing):
    """Vestiveis METALICOS do Ferreiro — kinds NOVOS (elmo/manoplas). Metal forjado; o source-block
    da forja garante metal (neutro) + madeira (especifico/forro) + erva (reagente). craft_key=ferreiro."""
    n = 0
    for kind, name, gender, slot in METAL_WEARABLES:
        if name in existing:
            continue
        db.session.add(BaseTemplate(
            kind=kind, slot=slot, craft_key="ferreiro",
            name=name, name_clean=name, gender=gender, category="vestivel",
            armor_class="", properties="", masteries="", price="", source="Ferreiro",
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
        ck = "alfaiate,joalheiro" if kind in JEWELRY_SHARED else "alfaiate"
        db.session.add(BaseTemplate(
            kind=kind, slot=slot, craft_key=ck,
            name=name, name_clean=name, gender=gender, category="vestivel",
            armor_class="", properties="", masteries="", price="", source="Alfaiate",
        ))
        existing.add(name)
        n += 1
    return n


def _add_jewelry_bases(existing):
    """Joias e focos do Joalheiro — kinds NOVOS (cajado/varinha/colar/broche/brinco/lente/
    oculos/tiara/anel/corrente). Slot de corpo so de classificacao/filtro.
    Oculos e COMPARTILHADO com o Inventor (joalheiro,inventor)."""
    n = 0
    for kind, name, gender, slot in JEWELRY_BASES:
        if name in existing:
            continue
        ck = "joalheiro,inventor" if kind == "oculos" else "joalheiro"
        db.session.add(BaseTemplate(
            kind=kind, slot=slot, craft_key=ck,
            name=name, name_clean=name, gender=gender, category="joia",
            armor_class="", properties="", masteries="", price="", source="Joalheiro",
        ))
        existing.add(name)
        n += 1
    return n


def _add_firearm_bases(existing):
    """Armas de fogo (firearms) do Inventor — secao excluida do Ferreiro. kind=arma,
    category=firearm, craft_key=inventor."""
    n = 0
    for w in parse_firearms():
        if w["name"] in existing:
            continue
        db.session.add(BaseTemplate(
            kind="arma", slot="Empunhadura", craft_key="inventor",
            name=w["name"], name_clean=w["name_clean"], gender=w["gender"],
            category=w["category"], damage=w["damage"], damage_type=w["damage_type"],
            properties=w["properties"], masteries=w["masteries"],
            price=w["price"], source=w["source"],
        ))
        existing.add(w["name"])
        n += 1
    return n


def _add_consumable_bases(existing):
    """Consumiveis do Inventor — kinds NOVOS (bomba/municao/granada). A descricao de area vai em
    `properties`. craft_key=inventor, category=consumivel, sem slot de corpo. O TIPO de dano de
    bomba/granada nao fica na base: e escolhido na forja (entre os elementos dos materiais, ou Fogo)."""
    n = 0
    for kind, name, gender, props in CONSUMABLE_BASES:
        if name in existing:
            continue
        db.session.add(BaseTemplate(
            kind=kind, slot="", craft_key="inventor",
            name=name, name_clean=name, gender=gender, category="consumivel",
            armor_class="", properties=props, masteries="", price="", source="Inventor",
        ))
        existing.add(name)
        n += 1
    return n


# Pocoes do Alquimista (kind 'pocao', craft_key=alquimista). Cada base EXIGE elementos especificos
# nos materiais da mistura (validado na forja, ver timers.POTION_REQUIREMENTS). 1 mistura = 2 pocoes.
# Efeito escala como os consumiveis: 3d6 no T1 (+1d6 por tier).
ALCHEMY_POTIONS = [
    ("Pocao de Cura Menor",
     "Bebida com uma acao: cura 3d6 no T1 (+1d6 por tier) de vida. Exige material Radiante na mistura."),
    ("Pocao de Energia Nefasta",
     "Cura 3d6 no T1 (+1d6 por tier) de um vampiro ou morto-vivo: a energia nefasta (necrotico) "
     "restaura os mortos em vez de feri-los. Exige material Necrotico na mistura."),
    ("Pocao Filosofal",
     "Panaceia: cura 3d6 no T1 (+1d6 por tier) de QUALQUER criatura — ate mortos-vivos e constructos, "
     "que normalmente nao podem ser curados. Exige Radiante + Necrotico na mistura."),
]


def _add_potion_bases(existing):
    """Pocoes do Alquimista (kind 'pocao'). 1 receita 'Pocao'/tier compartilhada pelas 3; cada base
    difere pelo requisito de elemento (timers.POTION_REQUIREMENTS). craft_key=alquimista, consumivel."""
    n = 0
    for name, props in ALCHEMY_POTIONS:
        if name in existing:
            continue
        db.session.add(BaseTemplate(
            kind="pocao", slot="", craft_key="alquimista",
            name=name, name_clean=name, gender="f", category="consumivel",
            armor_class="", properties=props, masteries="", price="", source="Alquimista",
        ))
        existing.add(name)
        n += 1
    return n


def _add_druidic_base(existing):
    """Simbolo Druidico do Escultor (kind NOVO 'druidico')."""
    if "Simbolo Druidico" in existing:
        return 0
    db.session.add(BaseTemplate(
        kind="druidico", slot="Foco", craft_key="escultor",
        name="Simbolo Druidico", name_clean="Simbolo Druidico", gender="m",
        category="foco", armor_class="", properties="", masteries="", price="", source="Escultor",
    ))
    existing.add("Simbolo Druidico")
    return 1


def _add_arrow_base(existing):
    """Flecha do Escultor — consumivel IGUAL a municao: lote de 40 por forja (2 sets de 20), sem
    dano de area proprio (o dano vem do arco). kind 'flecha', craft_key=escultor, category=consumivel."""
    if "Flecha" in existing:
        return 0
    db.session.add(BaseTemplate(
        kind="flecha", slot="", craft_key="escultor",
        name="Flecha", name_clean="Flecha", gender="f", category="consumivel",
        armor_class="", properties="Flechas para arcos (40 por forja: 2 sets de 20).",
        masteries="", price="", source="Escultor",
    ))
    existing.add("Flecha")
    return 1


def _add_scroll_base(existing):
    """Pergaminho do Escriba (kind NOVO 'pergaminho'). 1 base; o circulo (slot) e a magia/escola
    sao escolhidos na forja. craft_key=escriba, consumivel. Lote por forja (Recipe.output_quantity)."""
    if "Pergaminho" in existing:
        return 0
    db.session.add(BaseTemplate(
        kind="pergaminho", slot="", craft_key="escriba",
        name="Pergaminho", name_clean="Pergaminho", gender="m", category="consumivel",
        armor_class="", masteries="", price="", source="Escriba",
        properties="Pergaminho de magia: Energia + 1 elemento define a escola; circulo ate o "
                   "maior spell slot do personagem (upcast). A magia vem da lista de transcricao.",
    ))
    existing.add("Pergaminho")
    return 1


def _tag_escultor():
    """Adiciona 'escultor' ao craft_key das bases que o Escultor TAMBEM faz: armas contusivas
    (Conc) + arcos/bestas/dardo, armaduras leve/media, escudo, cajado e varinha (compartilhados)."""
    n = 0
    for b in BaseTemplate.query.all():
        hit = (
            (b.kind == "arma" and (b.damage_type == "Conc"
                                   or b.name.startswith(("Arco", "Besta")) or b.name == "Dardo"))
            or (b.kind == "armadura" and b.category in ("leve", "media"))
            or b.kind in ("escudo", "cajado", "varinha")
        )
        if hit:
            keys = [k for k in (b.craft_key or "").split(",") if k]
            if "escultor" not in keys:
                keys.append("escultor")
                b.craft_key = ",".join(keys)
                n += 1
    return n


def run(verbose=True):
    app = create_app()
    with app.app_context():
        existing = {b.name for b in BaseTemplate.query.all()}
        n_weapons = _add_weapon_bases(existing)
        n_armors = _add_armor_bases(existing)
        n_wear = _add_leather_wearables(existing)
        n_metalwear = _add_metal_wearables(existing)   # Elmo + Manoplas (Ferreiro)
        n_cloth = _add_cloth_bases(existing)
        n_jewel = _add_jewelry_bases(existing)
        n_druid = _add_druidic_base(existing)
        n_arrow = _add_arrow_base(existing)
        n_fire = _add_firearm_bases(existing)
        n_consum = _add_consumable_bases(existing)
        n_potion = _add_potion_bases(existing)
        n_scroll = _add_scroll_base(existing)   # Pergaminho do Escriba
        n_escultor = _tag_escultor()   # compartilha bases existentes com o Escultor (craft_key)
        db.session.commit()
        if verbose:
            total = BaseTemplate.query.count()
            print("Bases forjaveis (BaseTemplate):")
            print(f"  armas criadas    : {n_weapons}")
            print(f"  armaduras/escudo : {n_armors}")
            print(f"  vestiveis couro  : {n_wear}")
            print(f"  vestiveis metal (elmo/manoplas): {n_metalwear}")
            print(f"  bases de tecido  : {n_cloth}")
            print(f"  joias/focos      : {n_jewel}")
            print(f"  simbolo druidico : {n_druid}")
            print(f"  flecha (escultor): {n_arrow}")
            print(f"  firearms (inventor): {n_fire}")
            print(f"  consumiveis (inventor): {n_consum}")
            print(f"  pocoes (alquimista): {n_potion}")
            print(f"  pergaminho (escriba): {n_scroll}")
            print(f"  bases compart. escultor (tag): {n_escultor}")
            print(f"  total no catalogo: {total}")
    return (n_weapons + n_armors + n_wear + n_metalwear + n_cloth + n_jewel + n_druid + n_arrow
            + n_fire + n_consum + n_potion + n_scroll)


if __name__ == "__main__":
    run()
