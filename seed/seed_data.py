"""Popula o banco a partir dos documentos-fonte.

Estrategia: em vez de transcrever 108 receitas na mao, este seed *le* as tabelas
de `Profissao_Ferreiro.docx` e `Folha de calculo sem nome.xlsx` em tempo de seed
(usando seed/parsers.py) e gera profissoes, elementos, materiais, receitas e
encantamentos. Qualquer material citado numa receita que ainda nao exista e
criado na hora.

Rode:  python -m seed.seed_data       (a partir da raiz do projeto)
"""
import os
import re

from app import create_app
from app.extensions import db
from app.models import (
    Element, Material, Profession, Recipe, Enchantment,
)
from seed.parsers import read_xlsx, docx_tables

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATERIALS_XLSX = os.path.join(BASE, "Folha de cálculo sem nome.xlsx")
FERREIRO_DOCX = os.path.join(BASE, "Profissao_Ferreiro.docx")

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}

# ------------------------------------------------------------------ #
#  Os 11 elementos exigidos + rotulo de resistencia                  #
# ------------------------------------------------------------------ #
ELEMENTS = [
    "Eletrico", "Fogo", "Gelo", "Acido", "Veneno", "Necrotico",
    "Radiante", "Psiquico", "Trovao", "Energia", "Normal",
]


# ================================================================== #
#  >>> PONTO DE CONTRIBUICAO DO USUARIO  (modo learning) <<<         #
#  Mapeamento  afinidade(documento) -> elemento(jogo).               #
#  Veja a explicacao + trade-offs na conversa. Edite a vontade.      #
# ================================================================== #
def affinity_to_element(affinity_raw, material_name=""):
    """Recebe a afinidade crua do documento (ex.: 'Tempestade', 'Lunar, Celestial')
    e o nome do material, e devolve UM dos 11 elementos de `ELEMENTS`.

    Por que isto importa: os documentos usam ~28 afinidades tematicas
    (Base, Arcano, Umbral, Tempestade, ...), mas o jogo precisa de exatamente
    11 elementos para o nome do item ("Resistencia a <Elemento>"). Esta funcao
    e a ponte. Alguns casos tem mais de uma leitura valida:
      - 'Tempestade' pode virar Eletrico OU Trovao (Voltarita=eletrico,
        Casca Trovao=trovao) -> precisa olhar o NOME do material.
      - 'Agua'/'Frio' -> Gelo;  'Igneo'/'Infernal'/'Calor' -> Fogo.
      - 'Arcano'/'Etereo'/'Draconico'/'Feerico' -> Energia.
      - 'Celestial'/'Lunar'/'Espiritual'/'Sol' -> Radiante.
      - 'Umbral'/'Vampirico' -> Necrotico;  'Corrosivo' -> Acido.
      - 'Base'/'Natural'/'Industrial'/'Terra'/'Vigor'/'Ar' -> Normal.
    Veneno nao tem material na planilha (sera preenchido por gap-fill depois).

    DICA: normalize o texto (minusculo, sem acento) e cheque tokens.
    """
    raw = (affinity_raw or "").lower()
    name = (material_name or "").lower()

    # Caso especial: a afinidade "Tempestade" se divide entre Eletrico e Trovao
    if "trov" in name or "casca trov" in name:
        return "Trovao"
    if "voltar" in name:
        return "Eletrico"

    table = [
        (("corros",), "Acido"),
        (("igneo", "ígneo", "infernal", "fogo", "calor", "sol"), "Fogo"),
        (("frio", "agua", "água"), "Gelo"),
        (("tempestade",), "Eletrico"),
        (("psiqu", "psíqu"), "Psiquico"),
        (("umbral", "vampir", "vampír"), "Necrotico"),
        (("celest", "lunar", "espiritual"), "Radiante"),
        (("arcano", "etereo", "etéreo", "dracon", "dracôn", "feeri", "feéri"), "Energia"),
    ]
    for needles, elem in table:
        if any(n in raw for n in needles):
            return elem
    return "Normal"
# ================================================================== #
#  <<< FIM DO PONTO DE CONTRIBUICAO >>>                              #
# ================================================================== #


# afinidade tematica default p/ insumos criados (que nao estao na planilha),
# de acordo com a familia da receita do Ferreiro.
FAMILY_AFFINITY = {
    "Neutra": "Base",
    "Lunar": "Lunar",
    "Solar": "Celestial",
    "Umbral": "Umbral",
    "Cromatica": "Arcano",
    "Onirica": "Psiquico",
}

# nome do encantamento (sufixo do item) por elemento. Ex.: nivel 3 de Radiante -> "3 LUZ"
ENCHANT_NAME = {
    "Eletrico": "RAIO", "Fogo": "FOGO", "Gelo": "GELO", "Acido": "ACIDO",
    "Veneno": "VENENO", "Necrotico": "MORTE", "Radiante": "LUZ",
    "Psiquico": "MENTE", "Trovao": "TROVAO", "Energia": "ARCANO", "Normal": "Obra-prima",
}

RARITY_TO_TIER = {  # raridade textual -> tier (escala de 5, sem comum): incomum=1, raro=3, muito raro=5
    "comum": 1, "incomum": 1, "raro": 3, "muito raro": 5, "lendario": 5, "lendário": 5,
}
# tier (1-5) -> raridade do material (sem comum/lendario). Usado p/ rotular materiais pelo tier.
TIER_RARITY = {1: "Incomum", 2: "Incomum", 3: "Raro", 4: "Raro", 5: "Muito Raro"}


def _int_po(s):
    """'1.340 PO' -> 1340 ; '80 PO' -> 80 ; '—' -> 0."""
    digits = re.sub(r"[^\d]", "", s or "")
    return int(digits) if digits else 0


def _qty_name(cell):
    """'8x Ferro' -> (8, 'Ferro'). 'Ferro' -> (0, 'Ferro')."""
    m = re.match(r"\s*(\d+)\s*x\s*(.+)", cell or "", re.I)
    if m:
        return int(m.group(1)), m.group(2).strip()
    return 0, (cell or "").strip()


# ------------------------------------------------------------------ #
def seed_professions():
    profs = [
        ("minerador", "Minerador", "coleta", "Forca,Sabedoria",
         "Extrai metais e minerios das montanhas e cavernas. Base da linhagem de ferro do Ferreiro."),
        ("lenhador", "Lenhador", "coleta", "Forca,Constituicao",
         "Colhe madeiras nobres e estruturais das florestas."),
        ("herbalista", "Herbalista", "coleta", "Sabedoria,Inteligencia",
         "Coleta ervas, flores e fungos para consumiveis e reagentes."),
        ("cacador", "Cacador", "coleta", "Destreza,Sabedoria",
         "Rastreia bestas e extrai glandulas, couros e reagentes animais."),
        ("ferreiro", "Ferreiro", "artesao", "Forca,Constituicao",
         "Forja bases de armas, armaduras e escudos a partir de 20 materiais do mesmo tier."),
        ("coureiro", "Coureiro", "artesao", "Destreza,Constituicao",
         "Trabalha couro, peles e madeira (Cacador/Lenhador/Herbalista): arcos, chicotes, manguais, "
         "armaduras leves/medias, escudos e vestiveis (mascaras, chapeus, luvas, botas, cintos, bracadeiras)."),
        ("alfaiate", "Alfaiate", "artesao", "Carisma,Destreza",
         "Costura capas, asas, mantos, roupas, tabardos, chapeus, luvas, mascaras, cartas e simbolos "
         "sagrados. Usa materiais de QUALQUER trabalho (sem cadeia fixa)."),
        ("joalheiro", "Joalheiro", "artesao", "Inteligencia,Destreza",
         "Lapida joias e focos: cajados, varinhas, colares, simbolos sagrados, broches, brincos, "
         "lentes, oculos, tiaras, aneis e correntes. Usa materiais de QUALQUER trabalho."),
        ("escultor", "Escultor", "artesao", "Destreza,Sabedoria",
         "Entalha madeira e osso: armas contusivas, arcos, bestas, dardos, armaduras leves/medias, "
         "escudos, cajados, varinhas e simbolos druidicos. NAO usa metal do Minerador."),
        ("inventor", "Inventor", "artesao", "Inteligencia,Destreza",
         "Engenhoca polvora e mecanismos: armas de fogo, oculos, e consumiveis (bombas, municao "
         "para firearms e granadas). NAO usa materiais do Cacador."),
        ("alquimista", "Alquimista", "artesao", "Inteligencia,Sabedoria",
         "Refina insumos: ligas, oleos, resinas e reagentes de forja."),
        ("escriba", "Escriba", "artesao", "Inteligencia,Sabedoria,Carisma",
         "Transcreve magias em pergaminhos. Mistura Energia + 1 elemento p/ definir a escola; o "
         "circulo (slot) vai ate o maior spell slot do personagem, com upcast. Int, Sab ou Car."),
        ("encantador", "Encantador", "encantamento", "Inteligencia,Sabedoria,Carisma",
         "Desperta o poder: consome uma base crua + insumos e gera o item final encantado."),
    ]
    out = {}
    for key, name, cat, attr, desc in profs:
        p = Profession(key=key, name=name, category=cat, attribute=attr, description=desc)
        db.session.add(p)
        out[key] = p
    db.session.flush()
    return out


def seed_elements():
    out = {}
    for name in ELEMENTS:
        e = Element(name=name, resistance_label=f"Resistencia a {name}")
        db.session.add(e)
        out[name] = e
    db.session.flush()
    return out


def _material_price(rarity):
    """Preco setado simples por raridade (compra=venda*2 aprox.)."""
    base = {"comum": 20, "incomum": 60, "raro": 200, "muito raro": 600}.get(
        (rarity or "").lower(), 40)
    return base, base * 2  # (sell_price, buy_price)


def seed_materials_from_sheet(elements):
    """Le os 3 segmentos da planilha e cria Material por linha de conteudo."""
    grid = read_xlsx(MATERIALS_XLSX)["Folha1"]
    segment_source = ["minerador", "lenhador", "herbalista"]  # ordem dos cabecalhos
    seg = -1
    by_name = {}
    for row in grid:
        if not any(c.strip() for c in row):
            continue
        if row[0].strip() == "Nome":
            seg += 1
            continue
        if seg < 0:
            continue
        name = row[0].strip()
        rarity_text = (row[1].strip() if len(row) > 1 else "") or "Incomum"
        _tier = RARITY_TO_TIER.get(rarity_text.lower(), 1)
        rarity = TIER_RARITY[_tier]          # raridade derivada do tier (escala de 5, sem comum)
        affinity = row[2].strip() if len(row) > 2 else ""
        desc = row[3].strip() if len(row) > 3 else ""
        weapon = row[4].strip() if len(row) > 4 else ""
        # herbalista nao tem coluna Armadura; layout: Nome|Rar|Afin|Desc|Habilidade|Locais
        if seg == 2:
            armor, locations = "", (row[5].strip() if len(row) > 5 else "")
        else:
            armor = row[5].strip() if len(row) > 5 else ""
            locations = row[6].strip() if len(row) > 6 else ""
        elem_name = affinity_to_element(affinity, name)
        sell, buy = _material_price(rarity)
        m = Material(
            name=name, rarity=rarity, tier=_tier,
            role="neutro" if seg == 0 else "especifico",
            element_id=elements[elem_name].id, affinity_raw=affinity,
            source_profession=segment_source[min(seg, 2)],
            description=desc, weapon_effect=weapon, armor_effect=armor,
            locations=locations, sell_price=sell, buy_price=buy,
        )
        db.session.add(m)
        by_name[name] = m
    db.session.flush()
    return by_name


# Descricoes TEMATICAS (essencia sensorial por elemento) + substantivo por fonte, p/ os materiais
# gerados (orfaos de receita e gapfill do Inventor) no lugar do generico "Insumo <papel> ...".
_DESC_ESSENCE = {
    "Fogo":      "guarda um calor de forja e solta fagulhas ao quebrar",
    "Gelo":      "exala um halito gelido e se cobre de geada perene",
    "Acido":     "rezuma um humor corrosivo que assovia sobre o metal",
    "Eletrico":  "retem estatica e solta arcos azuis ao menor atrito",
    "Veneno":    "concentra uma peconha que castiga quem a manuseia mal",
    "Necrotico": "carrega uma podridao fria que repele a cura",
    "Radiante":  "reluz com uma luz presa, como brasa de sol",
    "Psiquico":  "vibra com sussurros que so a mente escuta",
    "Trovao":    "ressoa e estala com um estrondo contido",
    "Energia":   "pulsa com energia arcana crua, leve ao toque",
}
_SOURCE_NOUN = {"minerador": "Minerio", "lenhador": "Madeira", "herbalista": "Erva",
                "cacador": "Espolio", "alquimista": "Mistura"}


def _thematic_desc(noun, element, name=None):
    """'<Nome>, <substantivo> que <essencia do elemento>.'; Normal -> material bruto sem afinidade.

    O nome (unico) entra na frase p/ garantir DESCRICAO UNICA por material — varios materiais da
    mesma fonte+elemento nao podem repetir a mesma descricao (ex.: 5 minerios Necroticos)."""
    ess = _DESC_ESSENCE.get(element)
    body = f"{noun.lower()} que {ess}" if ess else f"{noun.lower()} sem afinidade elemental, base de receita"
    return f"{name}, {body}." if name else f"{noun} que {ess}." if ess else f"{noun} sem afinidade elemental, base de receita."


def _get_or_create_material(by_name, elements, name, role, tier, family, source=None):
    """Garante que um material citado numa receita exista; cria se faltar.

    Coletor por PAPEL (NUNCA 'alquimista', que e artesao — era o bug do reagente orfao):
      - reagente -> HERBALISTA (exclusivo; reagentes botanicos);
      - demais avulsos de receita -> MINERADOR (sao materiais 'de familia' = minerios/
        cristais, ex.: Prata Lunar, Ouro Solar, Ferro Umbral).
    Ervas/madeiras NOMEADAS ja existem em `by_name` (vindas da planilha) e sao reaproveitadas
    com a fonte correta — este default so afeta os materiais que faltavam.
    """
    if name in by_name:
        return by_name[name]
    if source is None:
        source = "herbalista" if role == "reagente" else "minerador"
    affinity = FAMILY_AFFINITY.get(family, "Base")
    elem_name = affinity_to_element(affinity, name)
    rarity = TIER_RARITY.get(tier, "Incomum")
    sell, buy = _material_price(rarity)
    m = Material(
        name=name, rarity=rarity, tier=tier, role=role,
        element_id=elements[elem_name].id, affinity_raw=affinity,
        source_profession=source, description=_thematic_desc(_SOURCE_NOUN.get(source, "Material"), elem_name, name),
        sell_price=sell, buy_price=buy,
    )
    db.session.add(m)
    db.session.flush()
    by_name[name] = m
    return m


def seed_ferreiro_recipes(professions, elements, by_name):
    tables = docx_tables(FERREIRO_DOCX)

    # tabela 1: tipo de base -> (neutro, especifico, reagente)
    qty_by_base = {}
    for row in tables[1][1:]:
        base = row[0].strip().rstrip("s").lower()  # "Armas" -> "arma"
        qty_by_base[base] = (_int_po(row[1]), _int_po(row[2]), _int_po(row[3]))

    # tabela 3: tier romano -> (materials_cost, insumos_cost, sale_value)
    cost_by_tier = {}
    for row in tables[3]:
        m = re.match(r"\s*(I|II|III|IV|V|VI)\b", row[0])
        if not m:
            continue
        cost_by_tier[ROMAN[m.group(1)]] = (_int_po(row[1]), _int_po(row[2]), _int_po(row[3]))

    ferreiro_id = professions["ferreiro"].id
    n = 0
    for tbl in tables[4:]:  # tabelas 4..21 = receitas
        header = [c.lower() for c in tbl[0]]
        if not (header and "base fabricada" in header[1]):
            continue
        for row in tbl[1:]:
            mt = re.match(r"\s*(I|II|III|IV|V|VI)\b", row[0])
            if not mt:
                continue
            tier = ROMAN[mt.group(1)]
            if tier > 5:        # escada de 5 tiers (comum removido); sem tier 6
                continue
            result_name = row[1].strip()           # "Arma Basico de Ferro Lunar"
            parts = result_name.split()
            base_word = parts[0]                     # Arma|Armadura|Escudo
            base_cat = base_word.lower()
            # familia = palavra apos "Ferro", senao Neutra
            family = "Neutra"
            if "Ferro" in parts:
                idx = parts.index("Ferro")
                if idx + 1 < len(parts):
                    family = parts[idx + 1]
            nq, sq, rq = qty_by_base.get(base_cat, (0, 0, 0))
            n_name = _qty_name(row[2])[1]
            s_name = _qty_name(row[3])[1]
            r_name = _qty_name(row[4])[1]
            n_mat = _get_or_create_material(by_name, elements, n_name, "neutro", tier, family, "minerador")
            s_mat = _get_or_create_material(by_name, elements, s_name, "especifico", tier, family)
            r_mat = _get_or_create_material(by_name, elements, r_name, "reagente", tier, family)
            mcost, icost, sale = cost_by_tier.get(tier, (0, 0, 0))
            rec = Recipe(
                profession_id=ferreiro_id, base_type=base_word, base_category=base_cat,
                family=family, tier=tier, result_name=result_name,
                element_id=s_mat.element_id,   # elemento da base vem do material especifico
                neutral_material_id=n_mat.id, specific_material_id=s_mat.id,
                reagent_material_id=r_mat.id, neutral_qty=nq, specific_qty=sq, reagent_qty=rq,
                materials_cost=mcost, insumos_cost=icost, sale_value=sale,
            )
            db.session.add(rec)
            n += 1
    db.session.flush()
    return n


# Coureiro: kind -> (base_type, (neutro,especifico,reagente) qty, fonte do especifico).
# neutro = SEMPRE cacador (osso/couro, nao-metal); reagente = SEMPRE herbalista.
# especifico = cacador (parte elemental) p/ couro/vestiveis; lenhador (madeira) p/ arma/escudo.
COUREIRO_KINDS = {
    "arma":       ("Arma",       (8, 6, 6),  "lenhador"),
    "armadura":   ("Armadura",   (10, 5, 5), "cacador"),
    "escudo":     ("Escudo",     (9, 6, 5),  "lenhador"),
    "mascara":    ("Mascara",    (4, 2, 2),  "cacador"),
    "chapeu":     ("Chapeu",     (4, 2, 2),  "cacador"),
    "luvas":      ("Luvas",      (4, 2, 2),  "cacador"),
    "botas":      ("Botas",      (4, 2, 2),  "cacador"),
    "cinto":      ("Cinto",      (4, 2, 2),  "cacador"),
    "bracadeira": ("Bracadeira", (4, 2, 2),  "cacador"),
}
# custo de insumos (gold) + valor de venda por tier (aba Artesaos): T1=incomum menor .. T5=muito raro menor.
COUREIRO_COST = {1: (80, 670), 2: (260, 1340), 3: (670, 2680),
                 4: (2170, 6030), 5: (2960, 8040)}


def seed_coureiro_recipes(professions):
    """Receitas do Coureiro (copia do Ferreiro p/ couro/madeira; so Cacador/Lenhador/Herbalista).

    Por (kind, tier): neutro = material do Cacador (osso/couro); especifico = parte do Cacador
    (elemento) ou madeira do Lenhador; reagente = reagente do Herbalista. O source-block do forge
    garante que o jogador so use materiais dessas cadeias (nunca metal do Minerador).
    """
    cou = professions["coureiro"].id

    def pick(sources, role, tier):
        """Primeiro material de `role`+`tier` na ordem de fontes dada (fallback)."""
        for s in sources:
            m = (Material.query.filter_by(source_profession=s, role=role, tier=tier)
                 .order_by(Material.name).first())
            if m:
                return m
        return None

    n = 0
    for kind, (base_type, (nq, sq, rq), spec_src) in COUREIRO_KINDS.items():
        for tier in range(1, 6):
            neu = pick(("cacador",), "neutro", tier)
            # especifico: fonte preferida; se faltar no tier, cai p/ outra fonte PERMITIDA ao
            # Coureiro (Cacador/Lenhador/Herbalista) — assim arco/escudo cobrem todos os tiers.
            spe = pick((spec_src, "cacador", "lenhador", "herbalista"), "especifico", tier)
            rea = pick(("herbalista",), "reagente", tier)
            if not (neu and spe and rea):
                continue
            icost, sale = COUREIRO_COST[tier]
            db.session.add(Recipe(
                profession_id=cou, base_type=base_type, base_category=kind,
                family="Neutra", tier=tier, result_name=f"{base_type} de Couro (T{tier})",
                element_id=spe.element_id,
                neutral_material_id=neu.id, specific_material_id=spe.id, reagent_material_id=rea.id,
                neutral_qty=nq, specific_qty=sq, reagent_qty=rq,
                materials_cost=0, insumos_cost=icost, sale_value=sale,
            ))
            n += 1
    db.session.flush()
    return n


# Vestiveis METALICOS do Ferreiro: Elmo (cabeca) + Manoplas (maos). neutro=metal (minerador),
# especifico=MADEIRA (lenhador, forro/punho -> elemento), reagente=erva (herbalista). Split 4/2/2,
# mesma economia dos vestiveis (COUREIRO_COST). kind -> (base_type, split).
FERREIRO_WEARABLE_KINDS = {
    "elmo":     ("Elmo",     (4, 2, 2)),
    "manoplas": ("Manoplas", (4, 2, 2)),
}


def seed_ferreiro_wearables(professions):
    """Receitas de Elmo e Manoplas do Ferreiro (1 por kind x tier 1-5). O Ferreiro forja a peca de
    METAL (neutro) com forro/punho de MADEIRA (especifico) e tratamento de ERVA (reagente)."""
    fer = professions["ferreiro"].id

    def pick(source, role, tier):
        return (Material.query.filter_by(source_profession=source, role=role, tier=tier)
                .order_by(Material.name).first())

    n = 0
    for kind, (base_type, (nq, sq, rq)) in FERREIRO_WEARABLE_KINDS.items():
        for tier in range(1, 6):
            neu = pick("minerador", "neutro", tier)        # metal (a peca)
            spe = pick("lenhador", "especifico", tier)     # madeira (forro/punho) -> elemento
            rea = pick("herbalista", "reagente", tier)     # tratamento
            if not (neu and spe and rea):
                continue
            icost, sale = COUREIRO_COST[tier]
            db.session.add(Recipe(
                profession_id=fer, base_type=base_type, base_category=kind,
                family="Neutra", tier=tier, result_name=f"{base_type} (T{tier})",
                element_id=spe.element_id,
                neutral_material_id=neu.id, specific_material_id=spe.id, reagent_material_id=rea.id,
                neutral_qty=nq, specific_qty=sq, reagent_qty=rq,
                materials_cost=0, insumos_cost=icost, sale_value=sale,
            ))
            n += 1
    db.session.flush()
    return n


# Profissoes "flexiveis": receitas com FKs de material NULOS => o forge nao fixa a fonte;
# quem restringe e o FORBIDDEN_SOURCES por profissao (Alfaiate sem minerador; Joalheiro sem
# cacador). Cada uma tem seu split. kind -> base_type.
ALFAIATE_KINDS = {
    "capa": "Capa", "asas": "Asas", "manto": "Manto", "roupa": "Roupa", "tabardo": "Tabardo",
    "carta": "Carta", "simbolo": "Simbolo", "chapeu": "Chapeu", "luvas": "Luvas", "mascara": "Mascara",
}
JOALHEIRO_KINDS = {
    "cajado": "Cajado", "varinha": "Varinha", "colar": "Colar", "simbolo": "Simbolo",
    "broche": "Broche", "brinco": "Brinco", "lente": "Lente", "oculos": "Oculos",
    "tiara": "Tiara", "anel": "Anel", "corrente": "Corrente",
}
# Escultor: split POR KIND (value = (base_type, (neutro, especifico, reagente))).
ESCULTOR_KINDS = {
    "arma": ("Arma", (8, 6, 6)), "armadura": ("Armadura", (10, 5, 5)),
    "escudo": ("Escudo", (9, 6, 5)), "cajado": ("Cajado", (6, 6, 4)),
    "varinha": ("Varinha", (6, 6, 4)), "druidico": ("Druidico", (6, 6, 4)),
    "flecha": ("Flecha", (2, 2, 2), 40),   # consumivel igual a municao (40 por forja, 2 sets de 20)
}
# Inventor: firearms (kind=arma, so as bases craft_key=inventor) + oculos (compartilhado) +
# consumiveis (bomba/municao/granada) com output_quantity (municao sai 20 por forja).
INVENTOR_KINDS = {
    "arma": ("Arma", (8, 6, 6)), "oculos": ("Oculos", (6, 6, 4)),
    "bomba": ("Bomba", (6, 4, 4), 2),       # 1 forja faz 2 bombas
    "municao": ("Municao", (2, 2, 2), 40),  # 1 forja faz 40 municoes (2 sets de 20)
    "granada": ("Granada", (3, 3, 2), 2),   # 1 forja faz 2 granadas
}
# Alquimista: 3 pocoes (mesmo kind 'pocao' -> 1 receita 'Pocao'/tier), cada base gateada por
# elemento na forja (Radiante/Necrotico). 1 mistura = 2 pocoes. Economia de consumivel.
ALQUIMISTA_KINDS = {
    "pocao": ("Pocao", (4, 3, 3), 2),   # 1 mistura faz 2 pocoes
}
# Economia dos CONSUMIVEIS (aba "Consumiveis" do Crafting.xlsx). Cada forja de consumivel consome
# EXATAMENTE 10 materiais (split 4/3/3: neutro=minerador, especifico=lenhador, reagente=herbalista).
# O custo alvo do lote vem da planilha (~476 no T1); a planilha valora o material por tier (Valor
# por Unidade). A DIFERENCA (custo_alvo - valor dos 10 materiais) vira INSUMO de gold, e como 10
# materiais ficam SEMPRE abaixo do alvo, o custo total bate o alvo EXATO em todos os tiers.
# Escala de 5 tiers (sem comum, sem T6).
#   tier:       1     2     3      4      5
#   custo alvo: 476   748   952    2448   3672
#   valor/un:   17    34    68     153    204
#   10 mats:    170   340   680    1530   2040
#   gold (dif): 306   408   272    918    1632
#   custo final:476   748   952    2448   3672   (= alvo exato)
# VENDA: o lote (1 Item) vale custo + LUCRO (planilha). 1 forja faz 2 bombas/granadas OU 40
# municoes (2 sets de 20); preco de 1 bomba = venda/2 (ex.: (476+250)/2 = 363 no T1).
#   lucro:      250   400   650    800    1000
#   venda lote: 726   1148  1602   3248   4672   (/2 = bomba/granada; /40 = municao)
CONSUMABLE_MAT_VALUE = {1: 17, 2: 34, 3: 68, 4: 153, 5: 204}
CONSUMABLE_MAT_COST = {1: 476, 2: 748, 3: 952, 4: 2448, 5: 3672}
CONSUMABLE_PROFIT = {1: 250, 2: 400, 3: 650, 4: 800, 5: 1000}
CONSUMABLE_SPLIT = (4, 3, 3)   # exatamente 10 materiais por forja
CONSUMABLE_KINDS_SET = {"bomba", "municao", "granada", "flecha", "pocao"}


def _seed_flex_recipes(prof_id, kinds, split):
    """Receitas 'flexiveis' (FKs de material nulos => fonte livre, controlada pela denylist do
    forge). `kinds`: {kind: base_type}, {kind: (base_type, split)} ou
    {kind: (base_type, split, output_quantity)} (consumiveis: municao=20 por forja)."""
    n = 0
    for kind, val in kinds.items():
        if isinstance(val, tuple):
            base_type, ksplit = val[0], val[1]
            output = val[2] if len(val) > 2 else 1
        else:
            base_type, ksplit, output = val, split, 1
        nq, sq, rq = ksplit
        is_consumable = kind in CONSUMABLE_KINDS_SET
        for tier in range(1, 6):
            if is_consumable:
                # exatamente 10 materiais por forja (4/3/3); a diferenca p/ o custo alvo vira gold
                tnq, tsq, trq = CONSUMABLE_SPLIT
                mcost = (tnq + tsq + trq) * CONSUMABLE_MAT_VALUE[tier]   # 10 * valor por unidade
                icost = max(0, CONSUMABLE_MAT_COST[tier] - mcost)       # diferenca -> insumo de gold
                sale = CONSUMABLE_MAT_COST[tier] + CONSUMABLE_PROFIT[tier]  # venda do lote = custo + lucro
            else:
                tnq, tsq, trq = nq, sq, rq                   # armas: regra dos 20 (8/6/6) etc.
                mcost = 0
                icost, sale = COUREIRO_COST[tier]
            db.session.add(Recipe(
                profession_id=prof_id, base_type=base_type, base_category=kind,
                family="Neutra", tier=tier, result_name=f"{base_type} (T{tier})",
                element_id=None, output_quantity=output,
                neutral_material_id=None, specific_material_id=None, reagent_material_id=None,
                neutral_qty=tnq, specific_qty=tsq, reagent_qty=trq,
                materials_cost=mcost, insumos_cost=icost, sale_value=sale,
            ))
            n += 1
    db.session.flush()
    return n


# Economia do ESCRIBA (aba Consumiveis do "Copia de Crafting.xlsx"): por CIRCULO (1-9), nao tier.
# Modelo "componentes + gold": o jogador da Energia + 1 elemento da escola (o portao); o CUSTO da
# planilha e cobrado em GOLD (insumo). Venda = custo + lucro. Produz N pergaminhos por forja.
ESCRIBA_OUTPUT = {1: 10, 2: 5, 3: 2, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1, 9: 1}
ESCRIBA_COST   = {1: 340, 2: 425, 3: 306, 4: 306, 5: 510, 6: 1258, 7: 3536, 8: 7650, 9: 10200}
ESCRIBA_PROFIT = {1: 250, 2: 250, 3: 250, 4: 250, 5: 400, 6: 400, 7: 650, 8: 800, 9: 1000}
ESCRIBA_COMPONENTS = (2, 2)   # 2 materiais de Energia (neutro) + 2 do elemento da escola (especifico)
# Tier dos componentes por circulo (HARDCODADO; espelha scribe.CIRCLE_MAT_TIER, escala de 5):
# T1->circulos 1-4, T2->5-6, T3->7, T4->8, T5->9.
ESCRIBA_MAT_TIER = {1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 3, 8: 4, 9: 5}


def _seed_escriba_recipes(prof_id):
    """9 receitas de Pergaminho, uma por CIRCULO (tier=1..9). FKs nulos (fonte livre); o portao
    Energia + elemento-da-escola e validado na forja.

    Custo TOTAL (planilha) = valor dos componentes (materiais) + INSUMO (gold). Como nas outras
    manufaturas, o insumo e a DIFERENCA: custo_alvo - valor dos componentes; assim o total
    (materiais + gold) bate o alvo EXATO (nao soma por cima)."""
    eq, sq = ESCRIBA_COMPONENTS
    ncomp = eq + sq
    n = 0
    for c in range(1, 10):
        mcost = ncomp * CONSUMABLE_MAT_VALUE[ESCRIBA_MAT_TIER[c]]   # valor dos 4 componentes (por tier)
        icost = max(0, ESCRIBA_COST[c] - mcost)                     # insumo de gold = diferenca
        db.session.add(Recipe(
            profession_id=prof_id, base_type="Pergaminho", base_category="pergaminho",
            family="Neutra", tier=c, result_name=f"Pergaminho ({c}o circulo)",
            element_id=None, output_quantity=ESCRIBA_OUTPUT[c],
            neutral_material_id=None, specific_material_id=None, reagent_material_id=None,
            neutral_qty=eq, specific_qty=sq, reagent_qty=0,
            materials_cost=mcost, insumos_cost=icost,
            sale_value=ESCRIBA_COST[c] + ESCRIBA_PROFIT[c],
        ))
        n += 1
    db.session.flush()
    return n


def gapfill_elements(elements):
    """Garante >=1 material por elemento (ex.: Veneno nao existe na planilha)."""
    created = []
    flavor = {
        "Veneno": ("Glandula Peconhenta", "Glandula extraida de bestas peconhentas; base de venenos."),
        "Trovao": ("Casca Trovao", "Casca seca que estala com eletricidade fraca."),
        "Eletrico": ("Voltarita", "Metal que conduz eletricidade e carrega estatica."),
    }
    for name, elem in elements.items():
        has = Material.query.filter_by(element_id=elem.id).first()
        if has:
            continue
        mname, desc = flavor.get(name, (f"Essencia de {name}", f"Reagente puro de {name}."))
        if Material.query.filter_by(name=mname).first():
            continue
        sell, buy = _material_price("incomum")
        db.session.add(Material(
            name=mname, rarity="Incomum", tier=2, role="reagente",
            element_id=elem.id, affinity_raw=name, source_profession="cacador",
            description=desc, sell_price=sell, buy_price=buy,
        ))
        created.append(mname)
    db.session.flush()
    return created


def gapfill_element_tiers(elements):
    """Garante >=1 material por elemento em CADA tier (1..5).

    A planilha cobre so parte da grade elemento x tier; aqui criamos os materiais
    tematicos curados (seed/generated_materials.py) para os buracos restantes,
    alternando a fonte metal/madeira/erva. Idempotente: so cria o que falta.
    """
    from seed.generated_materials import (
        GENERATED, SOURCE_ROLE, TIER_RARITY, ELEMENT_AFFINITY,
    )
    covered = {(m.element_id, m.tier) for m in Material.query.all()
               if m.element_id and m.tier}
    created = []
    for spec in GENERATED:
        elem = elements.get(spec["element"])
        if elem is None or (elem.id, spec["tier"]) in covered:
            continue
        if Material.query.filter_by(name=spec["name"]).first():
            continue
        role, source_prof, _ = SOURCE_ROLE[spec["source"]]
        rarity = TIER_RARITY[spec["tier"]]
        sell, buy = _material_price(rarity)
        db.session.add(Material(
            name=spec["name"], rarity=rarity, tier=spec["tier"], role=role,
            element_id=elem.id,
            affinity_raw=ELEMENT_AFFINITY.get(spec["element"], spec["element"]),
            source_profession=source_prof, description=spec["lore"],
            weapon_effect=spec["effect"], armor_effect=spec["effect"],
            sell_price=sell, buy_price=buy,
        ))
        covered.add((elem.id, spec["tier"]))
        created.append(spec["name"])
    db.session.flush()
    return created


def gapfill_job_grids(elements):
    """Grade CHEIA elemento x tier por PROFISSAO de coleta (substitui o gapfill global).

    Garante que CADA papel elemental de coleta — minerador/neutro, lenhador/especifico e
    herbalista/especifico — tenha um material para TODO elemento em TODO tier (1..5). O
    Cacador/especifico ja vem cheio de `creature_materials.py`. Chave = (profissao, papel,
    elemento, tier), e nao mais (elemento, tier) global: por isso fecha os buracos por-trabalho.

    Pass A: encaixa os materiais CURADOS (generated_materials.GENERATED) na celula do seu
            trabalho, preservando lore/efeito escritos a mao.
    Pass B: preenche o que sobrar com a grade gerada (element_tier_materials), com nome e
            descricao UNICOS por celula. Idempotente: nunca duplica nome.
    """
    from seed.generated_materials import (
        GENERATED, SOURCE_ROLE as GEN_SOURCE_ROLE, TIER_RARITY as GEN_TIER_RARITY,
        ELEMENT_AFFINITY as GEN_AFFINITY,
    )
    from seed.element_tier_materials import (
        SOURCES, ELEMENTS, TIERS, SOURCE_ROLE as GRID_SOURCE_ROLE, cell_spec,
    )

    # Espelha a regra pos-seed "minerador/especifico -> neutro": um metal elemental de receita
    # ja conta como cobertura do papel neutro do minerador (preserva o material curado).
    def _norm(prof, role):
        return (prof, "neutro") if (prof == "minerador" and role == "especifico") else (prof, role)

    have = {(_norm(m.source_profession, m.role) + (m.element_id, m.tier))
            for m in Material.query.all() if m.element_id and m.tier}
    taken = {m.name for m in Material.query.all()}
    created = []

    def _add(name, rarity, tier, role, elem_id, affinity, prof, lore, effect):
        sell, buy = _material_price(rarity)
        db.session.add(Material(
            name=name, rarity=rarity, tier=tier, role=role, element_id=elem_id,
            affinity_raw=affinity, source_profession=prof, description=lore,
            weapon_effect=effect, armor_effect=effect, sell_price=sell, buy_price=buy,
        ))
        taken.add(name)
        have.add((prof, role, elem_id, tier))
        created.append(name)

    # ---- Pass A: materiais curados nos seus trabalhos ----
    for spec in GENERATED:
        elem = elements.get(spec["element"])
        if elem is None:
            continue
        role, prof, _ = GEN_SOURCE_ROLE[spec["source"]]
        key = (prof, role, elem.id, spec["tier"])
        if key in have or spec["name"] in taken:
            continue
        rarity = GEN_TIER_RARITY[spec["tier"]]
        _add(spec["name"], rarity, spec["tier"], role, elem.id,
             GEN_AFFINITY.get(spec["element"], spec["element"]), prof,
             spec["lore"], spec["effect"])

    # ---- Pass B: grade gerada fecha o restante ----
    for source in SOURCES:
        role, prof, _label, _verb = GRID_SOURCE_ROLE[source]
        for el_name in ELEMENTS:
            elem = elements.get(el_name)
            if elem is None:
                continue
            for tier in TIERS:
                if (prof, role, elem.id, tier) in have:
                    continue
                spec = cell_spec(source, el_name, tier, taken)
                if spec is None:
                    continue
                _add(spec["name"], spec["rarity"], tier, role, elem.id,
                     spec["affinity"], prof, spec["lore"], spec["effect"])

    db.session.flush()
    return created


def seed_creature_materials(elements, by_name):
    """Espolios de Caca do Cacador (criaturas curadas em seed/creature_materials.py).

    Da ao Cacador um catalogo real: neutro = ossos/couro (a pele/couro abastece o Coureiro),
    especifico = partes elementais (a 'necessidade elemental' que o nao-metal precisa).
    Idempotente: pula nomes ja existentes.
    """
    from seed.creature_materials import CREATURE_MATERIALS, TIER_RARITY
    created = 0
    for spec in CREATURE_MATERIALS:
        if spec["name"] in by_name or Material.query.filter_by(name=spec["name"]).first():
            continue
        elem = elements.get(spec["element"], elements["Normal"])
        rarity = TIER_RARITY[spec["tier"]]
        sell, buy = _material_price(rarity)
        m = Material(
            name=spec["name"], rarity=rarity, tier=spec["tier"], role=spec["role"],
            element_id=elem.id, affinity_raw=spec.get("affinity", "Besta"),
            source_profession="cacador", description=spec["lore"],
            weapon_effect=spec["effect"], armor_effect=spec["effect"],
            locations=spec.get("locais", ""), sell_price=sell, buy_price=buy,
        )
        db.session.add(m)
        by_name[spec["name"]] = m
        created += 1
    db.session.flush()
    return created


def seed_enchantments(elements):
    n = 0
    for name, elem in elements.items():
        ench_name = ENCHANT_NAME.get(name, name.upper())
        # Normal (Obra-prima) nao tem elemento: nao da resistencia/magia — o bonus so reforca o
        # dano fisico da arma (ou a CA da armadura).
        if name == "Normal":
            desc = "Aumenta somente o dano padrao de uma arma (obra-prima; sem efeito elemental)."
        else:
            desc = f"Concede Resistencia a {name} e poder elemental crescente por nivel."
        db.session.add(Enchantment(
            name=ench_name, element_id=elem.id, max_level=3,
            rarity_slot="Incomum 2+ / Raro 3+ / Muito Raro 5+",
            effect_desc=desc,
        ))
        n += 1
    db.session.flush()
    return n


# Veneno do LENHADOR (madeira/seiva venenosa): Veneno so existia no Cacador, entao o Inventor
# (sem cacador) nao alcancava "Matadora de Besta" na municao. Estas madeiras (papel especifico,
# usavel pela municao) fecham o 14o tipo. 1 por tier. Tematico: arvores/seivas peconhentas.
POISON_WOODS = {  # tier -> (nome, descricao tematica do nome)
    1: ("Hera Venenosa", "Trepadeira de oleo urticante; o cerne destila um suco que arde e envenena."),
    2: ("Cicuta Arborea", "Madeira da cicuta: a seiva paralisa, ponta predileta de flechas furtivas."),
    3: ("Casca de Mancenilha", "Casca da arvore-da-morte; ate a chuva que escorre dela queima a pele."),
    4: ("Cerne do Teixo", "Lenho do teixo funebre, base de arcos mortais e de venenos lentos."),
    5: ("Raiz da Estricnina", "Raiz amarga da noz-vomica; um arranhao e o alvo convulsiona."),
}


def seed_lenhador_venom(elements):
    """1 madeira venenosa (Lenhador, Veneno, papel especifico) por tier, p/ o Inventor forjar
    municao de Veneno (Matadora de Besta). Idempotente."""
    veneno = elements.get("Veneno")
    if veneno is None:
        return 0
    tier_rarity = TIER_RARITY
    n = 0
    for tier, (name, desc) in POISON_WOODS.items():
        if Material.query.filter_by(name=name).first():
            continue
        sell, buy = _material_price(tier_rarity[tier])
        db.session.add(Material(
            name=name, rarity=tier_rarity[tier], tier=tier, role="especifico",
            element_id=veneno.id, affinity_raw="Veneno", source_profession="lenhador",
            description=desc, sell_price=sell, buy_price=buy,
        ))
        n += 1
    db.session.flush()
    return n


# Preenchimento da grade elemento x tier do INVENTOR (municao): 1 material NAO-cacador
# (minerador/lenhador/herbalista) por celula que so tinha cacador, p/ a municao alcancar todo
# elemento em todo tier (paridade com a flecha). NOMES CURADOS, um por celula: cada um ligado a
# sua CLASSE (minerio = gema/pedra; madeira = arvore/galho/seiva; erva = flor/raiz/esporo) e ao
# elemento, todos unicos. (tier, elemento, fonte, nome). Escala de 5 tiers (os antigos T6 sairam;
# Gelo/Energia que so tinham T6 desceram p/ T5). Distribuicao: 8 minerio / 9 madeira / 6 erva.
INVENTOR_GAP_MATERIALS = [
    # --- MINERADOR (gemas/pedras/minerios) ---
    (1, "Acido",    "minerador", "Vitriolo Bruto"),
    (3, "Acido",    "minerador", "Geoda Corrosiva"),
    (5, "Acido",    "minerador", "Nucleo de Acido Verde"),
    (1, "Psiquico", "minerador", "Quartzo Sussurrante"),
    (3, "Psiquico", "minerador", "Ametista Onirica"),
    (3, "Fogo",     "minerador", "Rubi Incandescente"),
    (5, "Fogo",     "minerador", "Coracao de Magma"),
    (4, "Gelo",     "minerador", "Safira Glacial"),
    # --- LENHADOR (arvores/galhos/seivas) ---
    (1, "Eletrico", "lenhador", "Galho Faiscante"),
    (2, "Eletrico", "lenhador", "Lenho Estatico"),
    (3, "Eletrico", "lenhador", "Cerne Tempestuoso"),
    (5, "Eletrico", "lenhador", "Carvalho do Trovao"),
    (3, "Gelo",     "lenhador", "Pinho Gelido"),
    (5, "Gelo",     "lenhador", "Lenho do Inverno Eterno"),
    (4, "Acido",    "lenhador", "Seiva Corrosiva"),
    (4, "Psiquico", "lenhador", "Salgueiro dos Sonhos"),
    (5, "Trovao",   "lenhador", "Tambor de Carvalho"),
    # --- HERBALISTA (flores/raizes/esporos) ---
    (1, "Trovao",   "herbalista", "Erva Ressoante"),
    (3, "Trovao",   "herbalista", "Flor do Estrondo"),
    (4, "Trovao",   "herbalista", "Raiz Trovejante"),
    (3, "Energia",  "herbalista", "Folha Arcana"),
    (5, "Energia",  "herbalista", "Flor Sideral"),
    (5, "Psiquico", "herbalista", "Esporo Onirico"),
]


def seed_inventor_gapfill(elements):
    """Cria os materiais NAO-cacador CURADOS (INVENTOR_GAP_MATERIALS) que fecham a grade elemento x
    tier da municao do Inventor. role=especifico (pegavel pela municao). Idempotente; pula a celula
    se ela ja tiver material nao-cacador (ex.: vindo da planilha)."""
    noncac = ("minerador", "lenhador", "herbalista")
    tier_rarity = TIER_RARITY
    covered = {(m.tier, m.element.name) for m in Material.query.filter(
        Material.source_profession.in_(noncac)).all()
        if m.element and m.element.name != "Normal" and m.tier}
    n = 0
    for tier, el, src, name in INVENTOR_GAP_MATERIALS:
        if (tier, el) in covered or Material.query.filter_by(name=name).first():
            continue
        sell, buy = _material_price(tier_rarity[tier])
        db.session.add(Material(
            name=name, rarity=tier_rarity[tier], tier=tier, role="especifico",
            element_id=elements[el].id, affinity_raw=el, source_profession=src,
            description=_thematic_desc(_SOURCE_NOUN[src], el, name),
            sell_price=sell, buy_price=buy,
        ))
        n += 1
    db.session.flush()
    return n


def run(verbose=True):
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()
        professions = seed_professions()
        elements = seed_elements()
        by_name = seed_materials_from_sheet(elements)
        n_recipes = seed_ferreiro_recipes(professions, elements, by_name)
        n_creatures = seed_creature_materials(elements, by_name)
        created = gapfill_elements(elements)
        created_tiers = gapfill_job_grids(elements)   # grade CHEIA por trabalho (elemento x tier)
        n_venom = seed_lenhador_venom(elements)   # Veneno do Lenhador -> Inventor alcanca Besta
        n_invgap = seed_inventor_gapfill(elements)   # grade elemento x tier nao-cacador (municao)
        n_coureiro = seed_coureiro_recipes(professions)
        n_ferwear = seed_ferreiro_wearables(professions)   # Elmo + Manoplas (Ferreiro)
        n_alfaiate = _seed_flex_recipes(professions["alfaiate"].id, ALFAIATE_KINDS, (5, 5, 10))
        n_joalheiro = _seed_flex_recipes(professions["joalheiro"].id, JOALHEIRO_KINDS, (6, 6, 4))
        n_escultor = _seed_flex_recipes(professions["escultor"].id, ESCULTOR_KINDS, (8, 6, 6))
        n_inventor = _seed_flex_recipes(professions["inventor"].id, INVENTOR_KINDS, (8, 6, 6))
        n_alquimista = _seed_flex_recipes(professions["alquimista"].id, ALQUIMISTA_KINDS, (4, 3, 3))
        n_escriba = _seed_escriba_recipes(professions["escriba"].id)   # pergaminhos por circulo 1-9
        n_ench = seed_enchantments(elements)
        # Regra do usuario: o Minerador SO produz NEUTROS (metal/gema = base estrutural). Os
        # elementos "especificos" vem de fontes organicas (madeira/erva/caca). Move p/ neutro os
        # materiais de minerador que ficaram como especifico (ex.: metais elementais de receita).
        moved_neutro = Material.query.filter_by(source_profession="minerador", role="especifico")\
            .update({"role": "neutro"}, synchronize_session=False)
        db.session.commit()
        if verbose:
            print("Seed concluido:")
            print(f"  profissoes : {Profession.query.count()}")
            print(f"  elementos  : {Element.query.count()}")
            print(f"  materiais  : {Material.query.count()}  (gap-fill elemento: {created or '-'})")
            print(f"  grade cheia por trabalho (elemento x tier): +{len(created_tiers)} material(is)")
            print(f"  receitas ferreiro: {n_recipes}")
            print(f"  receitas coureiro: {n_coureiro}")
            print(f"  receitas ferreiro vestivel (elmo/manoplas): {n_ferwear}")
            print(f"  receitas alfaiate: {n_alfaiate}")
            print(f"  receitas joalheiro: {n_joalheiro}")
            print(f"  receitas escultor: {n_escultor}")
            print(f"  receitas inventor: {n_inventor}")
            print(f"  receitas alquimista: {n_alquimista}")
            print(f"  receitas escriba (pergaminhos): {n_escriba}")
            print(f"  espolios de caca (cacador): +{n_creatures}")
            print(f"  encantos   : {n_ench}")
            # sanity: distribuicao de materiais por profissao de coleta
            for pk in ("minerador", "lenhador", "herbalista", "cacador"):
                c = Material.query.filter_by(source_profession=pk).count()
                print(f"    {pk:11}: {c} materiais")
            # sanity: cada elemento tem material?
            faltam = [e.name for e in Element.query.all()
                      if not Material.query.filter_by(element_id=e.id).first()]
            print(f"  elementos sem material: {faltam or 'nenhum (ok)'}")
            # sanity: cada (elemento x tier 1..5) tem material?
            faltam_grade = [f"{e.name} T{t}" for e in Element.query.all()
                            for t in range(1, 6)
                            if not Material.query.filter_by(element_id=e.id, tier=t).first()]
            print(f"  grade elemento x tier sem material: {faltam_grade or 'nenhum (ok)'}")


if __name__ == "__main__":
    run()
