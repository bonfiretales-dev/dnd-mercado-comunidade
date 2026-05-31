"""Materiais TEMATICOS gerados para fechar a cobertura elemento x tier.

A planilha-fonte so cobre alguns elementos em alguns tiers (Necrotico, Radiante e
Normal tinham cobertura cheia; os outros tinham 33 buracos). Para que TODO elemento
tenha pelo menos um material em CADA tier (1..5), curamos aqui materiais novos.

Distribuicao da FONTE em rodizio metal -> madeira -> erva (minerador / lenhador /
herbalista), espalhando os elementos entre as 3 profissoes de coleta: 11 de cada.
Cada material tem lore curta + UM efeito visual/tematico (descritivo, sem mecanica).

Fonte unica de verdade: o seed (gapfill_element_tiers) e o documento da wiki
(materiais_gerados.md, via write_doc) leem desta lista.
"""
import os

# fonte -> (role no modelo, profissao que coleta, rotulo p/ humanos)
SOURCE_ROLE = {
    "metal":   ("neutro",     "minerador",  "Metal"),
    "madeira": ("especifico", "lenhador",   "Madeira"),
    "erva":    ("especifico", "herbalista", "Erva"),
}

# raridade por tier (escala de 5, sem comum/lendario)
TIER_RARITY = {1: "Incomum", 2: "Incomum", 3: "Raro", 4: "Raro", 5: "Muito Raro"}

# afinidade tematica (familia) por elemento — evita exibir "Eletrico · Eletrico"
# no inventario e da um sabor de familia a cada material.
ELEMENT_AFFINITY = {
    "Eletrico": "Tempestade", "Fogo": "Igneo", "Gelo": "Glacial", "Acido": "Corrosivo",
    "Veneno": "Toxico", "Psiquico": "Onirico", "Trovao": "Ressonante", "Energia": "Arcano",
}

# Os 33 materiais (elemento x tier que faltava). 'effect' = um efeito visual/tematico.
GENERATED = [
    # ---------------- Eletrico ----------------
    {"element": "Eletrico", "tier": 1, "source": "metal",
     "name": "Fulgurita", "lore": "Vidro mineral formado quando um raio atinge a areia; guarda a estatica do impacto.",
     "effect": "Solta faiscas azuladas quando manuseada."},
    {"element": "Eletrico", "tier": 2, "source": "madeira",
     "name": "Cerne Faiscante", "lore": "Lenho de arvores atingidas por raios, ainda carregado de energia.",
     "effect": "Veios luminosos correm pela madeira como relampagos."},
    {"element": "Eletrico", "tier": 3, "source": "erva",
     "name": "Musgo Estatico", "lore": "Cresce nas torres onde a tempestade bate e guarda carga ao ser tocado.",
     "effect": "Arrepia os pelos por perto e solta pequenos estalos."},
    {"element": "Eletrico", "tier": 5, "source": "metal",
     "name": "Raiorita", "lore": "Cristal nascido onde um raio ancestral fundiu a rocha.",
     "effect": "Pulsa com luz eletrica azul no escuro."},
    {"element": "Eletrico", "tier": 6, "source": "madeira",
     "name": "Teixo Tempestuoso", "lore": "Cerne de teixo milenar que guarda uma tempestade adormecida.",
     "effect": "Crepita com arcos eletricos sob tensao."},
    # ---------------- Fogo ----------------
    {"element": "Fogo", "tier": 3, "source": "erva",
     "name": "Flor de Cinzas", "lore": "So brota em terra queimada; suas petalas fumegam devagar.",
     "effect": "Exala um fio de fumaca morna e um brilho alaranjado."},
    {"element": "Fogo", "tier": 5, "source": "metal",
     "name": "Brasarita", "lore": "Minerio que nunca esfria, arrancado de veios vulcanicos.",
     "effect": "Brilha em brasa constante, quente ao toque."},
    {"element": "Fogo", "tier": 6, "source": "madeira",
     "name": "Lenho Salamandra", "lore": "Madeira de arvore que vive dentro de crateras; arde sem se consumir.",
     "effect": "Linguas de chama dancam pela sua superficie."},
    # ---------------- Gelo ----------------
    {"element": "Gelo", "tier": 3, "source": "erva",
     "name": "Liquen Geada", "lore": "Liquen que congela o orvalho ao seu redor mesmo no verao.",
     "effect": "Cobre-se de cristais de gelo que nao derretem."},
    {"element": "Gelo", "tier": 4, "source": "metal",
     "name": "Gelalia", "lore": "Minerio azulado extraido do fundo de geleiras antigas.",
     "effect": "Sua superficie exala um vapor frio constante."},
    {"element": "Gelo", "tier": 6, "source": "madeira",
     "name": "Cerne Hibernal", "lore": "Cerne de pinheiro de picos eternos que nunca descongela.",
     "effect": "Cristais de gelo florescem ao longo dos veios."},
    # ---------------- Acido ----------------
    {"element": "Acido", "tier": 1, "source": "erva",
     "name": "Limo Caustico", "lore": "Limo de pantanos que corroi devagar o que toca.",
     "effect": "Goteja uma seiva que assovia ao tocar o metal."},
    {"element": "Acido", "tier": 3, "source": "metal",
     "name": "Verdigris", "lore": "Cobre velho impregnado de sais corrosivos.",
     "effect": "Coberto por uma patina verde que borbulha."},
    {"element": "Acido", "tier": 4, "source": "madeira",
     "name": "Cerne Corroido", "lore": "Madeira encharcada da seiva acida das samambaias gigantes.",
     "effect": "Pinga uma resina que mancha e corroi."},
    {"element": "Acido", "tier": 5, "source": "erva",
     "name": "Cogumelo Vitriolo", "lore": "Fungo raro cujo esporo dissolve ate a pedra.",
     "effect": "Solta esporos esverdeados que chiam no ar."},
    {"element": "Acido", "tier": 6, "source": "metal",
     "name": "Nucleo Vitriolico", "lore": "A pedra-mae dos acidos, pulsante e instavel.",
     "effect": "A casca racha e exsuda gotas fumegantes."},
    # ---------------- Veneno ----------------
    {"element": "Veneno", "tier": 1, "source": "madeira",
     "name": "Cerne Cicuta", "lore": "Lenho da cicuta-arborea, impregnado de toxina.",
     "effect": "A seiva escura entorpece a pele ao toque."},
    {"element": "Veneno", "tier": 3, "source": "erva",
     "name": "Dedaleira Negra", "lore": "Flor sombria de petalas que destilam veneno.",
     "effect": "Exala um perfume adocicado e toxico."},
    {"element": "Veneno", "tier": 4, "source": "metal",
     "name": "Arsenita", "lore": "Minerio palido de onde se extrai a peconha mineral.",
     "effect": "Cristais brancos afloram como geada venenosa."},
    {"element": "Veneno", "tier": 5, "source": "madeira",
     "name": "Lenho da Mae-Serpente", "lore": "Madeira de arvore onde viboras fazem ninho ha geracoes.",
     "effect": "Escamas de seiva toxica brilham pela casca."},
    {"element": "Veneno", "tier": 6, "source": "erva",
     "name": "Flor da Ultima Hora", "lore": "Flora lendaria cujo nectar mata numa unica gota.",
     "effect": "As petalas pulsam com uma seiva purpura."},
    # ---------------- Psiquico ----------------
    {"element": "Psiquico", "tier": 1, "source": "metal",
     "name": "Ametista Sussurrante", "lore": "Cristal roxo que ecoa os pensamentos de quem esta perto.",
     "effect": "Emite um zumbido suave sentido na mente."},
    {"element": "Psiquico", "tier": 3, "source": "madeira",
     "name": "Cerne Onirico", "lore": "Cerne de arvore que cresce sobre quem dorme em sonhos.",
     "effect": "Imagens difusas tremeluzem sob a casca."},
    {"element": "Psiquico", "tier": 4, "source": "erva",
     "name": "Cogumelo Vidente", "lore": "Fungo que mostra vislumbres do que esta por vir a quem o colhe.",
     "effect": "O chapeu reflete cores que mais ninguem ve."},
    {"element": "Psiquico", "tier": 5, "source": "metal",
     "name": "Cerebrita", "lore": "Minerio dobrado como os sulcos de um cerebro.",
     "effect": "Pulsa de leve em sincronia com quem o segura."},
    {"element": "Psiquico", "tier": 6, "source": "madeira",
     "name": "Teixo dos Mil Sonhos", "lore": "Arvore lendaria que guarda os sonhos de quem repousou sob ela.",
     "effect": "Murmurios distantes emanam dos seus veios."},
    # ---------------- Trovao ----------------
    {"element": "Trovao", "tier": 1, "source": "erva",
     "name": "Erva Estrondo", "lore": "Planta cujas vagens estouram com um estalo seco.",
     "effect": "Estala como um trovao minusculo ao ser colhida."},
    {"element": "Trovao", "tier": 3, "source": "metal",
     "name": "Tonarita", "lore": "Minerio que ressoa como um sino quando golpeado.",
     "effect": "Vibra com um zumbido grave audivel a distancia."},
    {"element": "Trovao", "tier": 4, "source": "madeira",
     "name": "Cerne Ressonante", "lore": "Lenho de tambor sagrado, guarda o eco dos rituais.",
     "effect": "Devolve um estrondo abafado a cada toque."},
    {"element": "Trovao", "tier": 5, "source": "erva",
     "name": "Junco Ribombante", "lore": "Junco oco que ribomba ao vento como um trovao distante.",
     "effect": "Ressoa um estrondo grave quando soprado."},
    {"element": "Trovao", "tier": 6, "source": "metal",
     "name": "Sino Primordial", "lore": "Fragmento do primeiro trovao, cristalizado em metal.",
     "effect": "Um estrondo surdo pulsa do seu interior."},
    # ---------------- Energia ----------------
    {"element": "Energia", "tier": 3, "source": "madeira",
     "name": "Cerne Arcano", "lore": "Cerne de arvore que cresceu sobre uma veia de magia.",
     "effect": "Runas tenues acendem e apagam pela casca."},
    {"element": "Energia", "tier": 6, "source": "erva",
     "name": "Flor do Vazio", "lore": "Flora eterea que floresce onde a magia e mais densa.",
     "effect": "As petalas reluzem com uma luz arcana flutuante."},
]

# Escala de 5 tiers (sem comum/lendario): descarta as entradas T6 (a escada perdeu o topo).
GENERATED = [g for g in GENERATED if g["tier"] <= 5]


def write_doc(path=None):
    """Gera o documento markdown dos materiais gerados (p/ a Wiki). Fonte: GENERATED."""
    if path is None:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(base, "materiais_gerados.md")
    by_element = {}
    for m in GENERATED:
        by_element.setdefault(m["element"], []).append(m)
    lines = [
        "# Materiais gerados (cobertura elemento x tier)",
        "",
        "Materiais tematicos criados para garantir **pelo menos um material por "
        "elemento em cada tier** (1-5). A fonte alterna entre Metal (minerador), "
        "Madeira (lenhador) e Erva (herbalista). Cada um traz lore curta e um "
        "efeito visual/tematico. _Gerado automaticamente de `seed/generated_materials.py`._",
        "",
        f"Total: **{len(GENERATED)}** materiais.",
        "",
    ]
    for element in sorted(by_element):
        lines.append(f"## {element}")
        lines.append("")
        lines.append("| Tier | Fonte | Raridade | Material | Efeito | Lore |")
        lines.append("|---|---|---|---|---|---|")
        for m in sorted(by_element[element], key=lambda x: x["tier"]):
            label = SOURCE_ROLE[m["source"]][2]
            rarity = TIER_RARITY[m["tier"]]
            lines.append(
                f"| T{m['tier']} | {label} | {rarity} | **{m['name']}** | "
                f"{m['effect']} | {m['lore']} |")
        lines.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return path
