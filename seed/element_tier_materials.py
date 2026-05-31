"""Grade COMPLETA elemento x tier por PROFISSAO de coleta (metal/madeira/erva).

Motivacao: o `gapfill_element_tiers` antigo so garantia >=1 material por (elemento,tier)
GLOBALMENTE (qualquer profissao servia). Resultado: minerador/neutro, lenhador/especifico e
herbalista/especifico ficavam cheios de buracos — era impossivel, p.ex., forjar uma espada
Eletrico+Psiquico no T5 (faltava minerador-Eletrico-neutro e lenhador-Psiquico-especifico).

Aqui geramos a grade INTEIRA — para cada fonte (metal, madeira, erva), cada elemento e cada
tier (1..5) — com NOME UNICO e DESCRICAO UNICA. O seed insere apenas as celulas que ainda
nao existem para aquele (profissao, papel), preservando os materiais ja curados.

Convencao de nome (sem problema de genero em PT): "<Substantivo da fonte/tier> de <Familia>".
  - o substantivo escala com o tier e identifica a fonte (Cascalho->Nucleo de metal etc.);
  - a familia identifica o elemento (Tempestade=Eletrico, Brasa=Fogo...).
  => 15 substantivos (3 fontes x 5 tiers) x 10 familias = 150 nomes distintos por construcao.

A descricao combina: sensorial do elemento + substantivo/profissao + intensidade do tier,
garantindo string unica por (fonte, elemento, tier).

Fonte unica de verdade: o seed (`gapfill_job_grids`) e a Wiki (`write_doc`) leem deste modulo.
"""

# fonte -> (papel no modelo, profissao que coleta, rotulo humano, "verbo" da coleta)
SOURCE_ROLE = {
    "metal":   ("neutro",     "minerador",  "Metal",   "extraido por mineradores"),
    "madeira": ("especifico", "lenhador",   "Madeira", "cortado por lenhadores"),
    "erva":    ("especifico", "herbalista", "Erva",    "colhido por herbalistas"),
}

# substantivo que escala com o tier (1..5), distinto entre as 3 fontes (=> 15 unicos).
# Cada celula tem um substantivo PRIMARIO + alternativas: se o nome "<primario> de <familia>"
# ja existir no banco (coincidencia com material curado), o seed usa a proxima alternativa.
SOURCE_NOUNS = {
    "metal":   {1: ["Cascalho", "Seixo"],  2: ["Minerio", "Pepita"], 3: ["Veio", "Filao"],
                4: ["Cristal", "Gema"],     5: ["Nucleo", "Geodo"]},
    "madeira": {1: ["Graveto", "Lasca"],    2: ["Galho", "Ramo"],     3: ["Lenho", "Tronco"],
                4: ["Cerne", "No"],         5: ["Amago", "Resina"]},
    "erva":    {1: ["Broto", "Rebento"],    2: ["Folha", "Folhagem"], 3: ["Raiz", "Caule"],
                4: ["Flor", "Petala"],      5: ["Essencia", "Nectar"]},
}

# familia (substantivo) por elemento — entra no nome como "... de <familia>"
ELEMENT_FAMILY = {
    "Eletrico":  "Tempestade",
    "Fogo":      "Brasa",
    "Gelo":      "Geada",
    "Acido":     "Vitriolo",
    "Veneno":    "Peconha",
    "Necrotico": "Sepulcro",
    "Radiante":  "Aurora",
    "Psiquico":  "Vislumbre",
    "Trovao":    "Estrondo",
    "Energia":   "Mana",
}

# afinidade exibida no inventario ("feito de") — familia tematica do elemento
ELEMENT_AFFINITY = {
    "Eletrico": "Tempestade", "Fogo": "Igneo", "Gelo": "Glacial", "Acido": "Corrosivo",
    "Veneno": "Toxico", "Necrotico": "Funebre", "Radiante": "Celeste", "Psiquico": "Onirico",
    "Trovao": "Ressonante", "Energia": "Arcano",
}

# frase sensorial por elemento (mesma voz de enchant_data.SENSORY_FLAVOR)
ELEMENT_SENSORY = {
    "Eletrico":  "crepita com fagulhas azuis e arrepia o ar ao redor",
    "Fogo":      "irradia um calor seco e um brilho de brasa viva",
    "Gelo":      "exala um halito frio e se cobre de fina geada",
    "Acido":     "goteja um verniz que assovia ao tocar o metal",
    "Veneno":    "destila um aroma adocicado e perigoso",
    "Necrotico": "puxa a luz ao redor e parece sussurrar no escuro",
    "Radiante":  "brilha com uma luz dourada, suave e constante",
    "Psiquico":  "vibra com um zumbido que so a mente percebe",
    "Trovao":    "ribomba surdo a cada movimento brusco",
    "Energia":   "reluz com runas arcanas que flutuam na superficie",
}

# intensidade narrativa por tier (entra no fim da descricao)
TIER_INTENSITY = {
    1: "Uma fagulha tenue do poder, ainda crua.",
    2: "O poder ja se firma, perceptivel ao toque.",
    3: "Uma corrente estavel e confiavel da forca.",
    4: "Intenso, dificil de conter.",
    5: "Pulsa com uma intensidade primordial.",
}

# raridade por tier (escala de 5)
TIER_RARITY = {1: "Incomum", 2: "Incomum", 3: "Raro", 4: "Raro", 5: "Muito Raro"}

ELEMENTS = ["Eletrico", "Fogo", "Gelo", "Acido", "Veneno",
            "Necrotico", "Radiante", "Psiquico", "Trovao", "Energia"]
SOURCES = ["metal", "madeira", "erva"]
TIERS = [1, 2, 3, 4, 5]


def _noun(source, tier):
    """Substantivo primario da fonte/tier."""
    return SOURCE_NOUNS[source][tier][0]


def name_candidates(source, element, tier):
    """Nomes candidatos (primario + alternativas) p/ a celula, na ordem de preferencia."""
    fam = ELEMENT_FAMILY[element]
    return [f"{noun} de {fam}" for noun in SOURCE_NOUNS[source][tier]]


def _name(source, element, tier):
    """Nome canonico (primario) — usado na grade/doc."""
    return name_candidates(source, element, tier)[0]


def _description(source, element, tier, noun=None):
    # Apposicao sem participio => sem concordancia de genero (Folha/Raiz/Flor sao femininos).
    noun = noun or _noun(source, tier)
    label = SOURCE_ROLE[source][2]
    prof = SOURCE_ROLE[source][1]
    sens = ELEMENT_SENSORY[element]
    fam = ELEMENT_FAMILY[element]
    return (f"{sens.capitalize()}. {noun} da fonte {label} ({prof}), afinidade {fam}. "
            f"{TIER_INTENSITY[tier]}")


def _effect(element):
    return ELEMENT_SENSORY[element].capitalize() + "."


def cell_spec(source, element, tier, taken_names):
    """Spec da celula com o 1o nome candidato livre (fora de `taken_names`), com a descricao
    casando o substantivo escolhido. Devolve None se todos os candidatos ja existem."""
    fam = ELEMENT_FAMILY[element]
    role, prof, _label, _verb = SOURCE_ROLE[source]
    for noun in SOURCE_NOUNS[source][tier]:
        name = f"{noun} de {fam}"
        if name in taken_names:
            continue
        return {
            "source": source, "role": role, "source_profession": prof,
            "element": element, "tier": tier, "name": name,
            "lore": _description(source, element, tier, noun=noun),
            "effect": _effect(element),
            "affinity": ELEMENT_AFFINITY[element], "rarity": TIER_RARITY[tier],
        }
    return None


def grid_specs():
    """Lista de TODAS as celulas (fonte x elemento x tier). Cada dict:
    {source, role, source_profession, element, tier, name, lore, effect, affinity, rarity}.
    O seed insere so as celulas faltantes por (profissao, papel)."""
    specs = []
    for source in SOURCES:
        role, prof, _label, _verb = SOURCE_ROLE[source]
        for element in ELEMENTS:
            for tier in TIERS:
                specs.append({
                    "source": source,
                    "role": role,
                    "source_profession": prof,
                    "element": element,
                    "tier": tier,
                    "name": _name(source, element, tier),
                    "lore": _description(source, element, tier),
                    "effect": _effect(element),
                    "affinity": ELEMENT_AFFINITY[element],
                    "rarity": TIER_RARITY[tier],
                })
    return specs


def assert_unique():
    """Sanidade: nomes e descricoes da grade sao todos distintos (150 cada)."""
    specs = grid_specs()
    names = [s["name"] for s in specs]
    descs = [s["lore"] for s in specs]
    assert len(names) == len(set(names)), "nomes duplicados na grade!"
    assert len(descs) == len(set(descs)), "descricoes duplicadas na grade!"
    return len(specs)


def write_doc(path=None):
    """Gera markdown da grade COMPLETA elemento x tier por profissao (p/ a Wiki)."""
    import os
    if path is None:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(base, "grade_elemento_tier.md")
    specs = grid_specs()
    by_src = {}
    for s in specs:
        by_src.setdefault(s["source"], {}).setdefault(s["element"], {})[s["tier"]] = s
    lines = [
        "# Grade completa: material por elemento x tier x profissao",
        "",
        "Para que **todo elemento tenha um material em cada tier (1-5) em cada profissao de "
        "coleta**, esta grade preenche as 3 fontes elementais — Metal (minerador, papel "
        "*neutro*), Madeira (lenhador, *especifico*) e Erva (herbalista, *especifico*). "
        "O Cacador (*especifico*, partes de criatura) ja tem a grade cheia em "
        "`creature_materials.py`. _Gerado de `seed/element_tier_materials.py`._",
        "",
    ]
    for source in SOURCES:
        role, prof, label, _verb = SOURCE_ROLE[source]
        lines.append(f"## {label} — {prof} ({role})")
        lines.append("")
        lines.append("| Elemento | T1 | T2 | T3 | T4 | T5 |")
        lines.append("|---|---|---|---|---|---|")
        for element in ELEMENTS:
            cells = by_src[source][element]
            row = [element] + [f"{cells[t]['name']}" for t in TIERS]
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return path
