"""Conteudo curado do Encantamento: magia por elemento, efeitos defensivos e flavor.

Runtime (nao vai para tabela do banco): usado por naming (flavor), pela seleção de
encantamento (work) e pela Wiki. 1 magia-assinatura por elemento; os circulos superiores
liberados pela raridade usam a MESMA magia em versao mais forte (refinavel depois).
"""

# magia-assinatura por elemento (truque/cantrip de referencia). Normal nao concede magia.
ELEMENT_SPELL = {
    "Eletrico":  ("Maos Eletrizantes", "Descarga eletrica no toque que faz o alvo tremer."),
    "Fogo":      ("Chama Produzida", "Conjura uma chama que ilumina e pode ser arremessada."),
    "Gelo":      ("Raio de Gelo", "Um feixe gelido que fere e reduz o passo do alvo."),
    "Acido":     ("Salpico Acido", "Bolha corrosiva que se desfaz sobre o alvo."),
    "Veneno":    ("Borrifo Venenoso", "Nevoa toxica que castiga quem falha a salvaguarda."),
    "Necrotico": ("Toque Arrepiante", "Mao espectral que drena e impede a cura do alvo."),
    "Radiante":  ("Luz", "Faz um objeto brilhar como tocha, dissipando trevas."),
    "Psiquico":  ("Mensagem", "Sussurra uma mensagem so para quem voce escolhe ouvir."),
    "Trovao":    ("Estrondo", "Uma onda de som que faz o ar (e os inimigos) estremecerem."),
    "Energia":   ("Maos Magicas", "Uma mao espectral arcana que manipula objetos a distancia."),
    "Normal":    None,
}

# Magias REAIS por (elemento x circulo), escolhidas por TEMATICA (combinam com o elemento: Fogo=fogo,
# Eletrico=raio, Veneno=peconha, Psiquico=mente, Energia=arcano/forca...), NAO pela escola. Fonte
# preferida: CLERIGO/FEITICEIRO/BARDO; algumas celulas usam MAGO/DRUIDA/PALADINO quando o tema so existe
# nessas listas (marcadas abaixo). 1 magia por celula; o circulo do encanto = o nivel da magia
# (truque=0 .. 5o). Grade COMPLETA: 60/60 (truque..5o para os 10 elementos; Trovao c4 = Call of the Wild).
# Fora de Clerigo/Feiticeiro/Bardo: Melf's Acid Arrow, Transmute Rock, Jallarzi's Storm of Radiance,
# Otiluke's Resilient Sphere (Mago/Druida); Destructive Wave (Paladino); Moonbeam (Druida).
# (Creeping Rot=Feiticeiro e Call of the Wild=Bardo ja estao dentro de Clerigo/Feiticeiro/Bardo.)
ELEMENT_SPELLS = {
    "Fogo":      {0: "Fire Bolt", 1: "Burning Hands", 2: "Scorching Ray", 3: "Fireball", 4: "Wall of Fire", 5: "Flame Strike"},
    "Gelo":      {0: "Ray of Frost", 1: "Ice Knife", 2: "Snilloc's Snowball Swarm", 3: "Sleet Storm", 4: "Ice Storm", 5: "Cone of Cold"},
    "Eletrico":  {0: "Shocking Grasp", 1: "Witch Bolt", 2: "Dragon's Breath", 3: "Lightning Bolt", 4: "Storm Sphere", 5: "Jallarzi's Storm of Radiance"},
    "Trovao":    {0: "Thunderclap", 1: "Thunderwave", 2: "Shatter", 3: "Thunder Step", 4: "Call of the Wild", 5: "Destructive Wave"},
    "Acido":     {0: "Acid Splash", 1: "Tasha's Caustic Brew", 2: "Melf's Acid Arrow", 3: "Creeping Rot", 4: "Vitriolic Sphere", 5: "Transmute Rock"},
    "Veneno":    {0: "Poison Spray", 1: "Ray of Sickness", 2: "Protection from Poison", 3: "Stinking Cloud", 4: "Sickening Radiance", 5: "Cloudkill"},
    "Necrotico": {0: "Chill Touch", 1: "Inflict Wounds", 2: "Wither and Bloom", 3: "Vampiric Touch", 4: "Blight", 5: "Enervation"},
    "Radiante":  {0: "Sacred Flame", 1: "Guiding Bolt", 2: "Moonbeam", 3: "Spirit Guardians", 4: "Guardian of Faith", 5: "Wall of Light"},
    "Psiquico":  {0: "Mind Sliver", 1: "Dissonant Whispers", 2: "Hold Person", 3: "Intellect Fortress", 4: "Raulothim's Psychic Lance", 5: "Synaptic Static"},
    "Energia":   {0: "Sorcerous Burst", 1: "Magic Missile", 2: "Spiritual Weapon", 3: "Counterspell", 4: "Otiluke's Resilient Sphere", 5: "Bigby's Hand"},
}

# efeito defensivo do SLOT 1 (alternativa ao bonus). 'kinds' = tipos de item em que pode
# entrar (pre-requisito). Hoje so temos arma/armadura/escudo; quando o Joalheiro/Alfaiate
# trouxerem anel/bota/capa/luvas/tatuagem, basta declarar os 'kinds' do efeito.
DEFENSIVE_EFFECTS = {
    "crit": {
        "name": "Imunidade a Critico", "tier": 1, "pts": 6,
        "kinds": ("armadura", "escudo"),
        "desc": "Acertos criticos contra voce viram acertos normais.",
    },
}

# efeito especial de SLOT 2 por ELEMENTO (alem de dados/resistencia).
# Evasao de Magia: so para o elemento Energia, SO em armadura, item tier 2+, 4 pontos (armadura mizium).
SLOT2_SPECIAL = {
    "Energia": {
        "key": "evasion", "name": "Evasao de Magia", "tier": 2, "pts": 4,
        "kinds": ("armadura",),
        "desc": "Ao falhar salvaguarda de Forca ou Constituicao contra magia, voce "
                "sofre apenas metade do efeito.",
    },
}


def slot2_special_for(element):
    """Efeito especial de slot 2 do elemento (ex.: Energia -> Evasao de Magia), ou None."""
    return SLOT2_SPECIAL.get(element)


# "Matadora de [tipo]" para municao/flecha: o MATERIAL elemental da municao libera o tipo de
# criatura, e o encanto da +1d6 do elemento SO contra aquele tipo (dano base = o da arma). Mapa
# tipo_de_criatura -> elemento, distribuido tematicamente (humanoide=psiquico, gosma=gelo,
# planta=fogo fixos pelo usuario; demais por afinidade D&D).
CREATURE_SLAYER = {
    "Aberracao":      "Psiquico",
    "Humanoide":      "Psiquico",
    "Gosma":          "Gelo",
    "Fada":           "Gelo",
    "Planta":         "Fogo",
    "Morto-vivo":     "Radiante",
    "Demonio":        "Radiante",
    "Celestial":      "Necrotico",
    "Besta":          "Veneno",
    "Constructo":     "Eletrico",
    "Gigante":        "Trovao",
    "Monstruosidade": "Acido",
    "Dragao":         "Energia",
    "Elemental":      "Energia",
}


def slayers_for_elements(elements):
    """Tipos de criatura que uma municao com esses elementos de material pode 'matar'.
    Devolve [(tipo, elemento), ...] ordenado por tipo, p/ as opcoes do encanto de municao."""
    els = set(elements or [])
    return sorted((t, e) for t, e in CREATURE_SLAYER.items() if e in els)

# frase sensorial por elemento, p/ o flavor narrativo da aparencia do item.
SENSORY_FLAVOR = {
    "Eletrico":  "crepita com arcos azuis e arrepia o ar ao redor",
    "Fogo":      "emana um calor seco e um brilho de brasa viva",
    "Gelo":      "exala um halito frio e se cobre de fina geada",
    "Acido":     "goteja um verniz que assovia baixinho ao tocar metal",
    "Veneno":    "destila um aroma adocicado e perigoso",
    "Necrotico": "puxa a luz ao redor e parece sussurrar no escuro",
    "Radiante":  "brilha com uma luz dourada suave e constante",
    "Psiquico":  "vibra com um zumbido que so a mente percebe",
    "Trovao":    "ribomba surdo a cada movimento brusco",
    "Energia":   "reluz com runas arcanas que flutuam sobre a superficie",
    "Normal":    "ostenta um acabamento impecavel de obra-prima",
}


def spell_for(element_name):
    """(nome, desc) do truque-assinatura antigo do elemento, ou None. LEGADO (use enchant_spells)."""
    return ELEMENT_SPELL.get(element_name)


def enchant_spells(element_name):
    """{circulo: nome_da_magia} das magias reais do elemento (escolhidas por TEMATICA), ou {} se o
    elemento nao tem magias mapeadas (so Normal)."""
    return ELEMENT_SPELLS.get(element_name, {})


def enchant_spell(element_name, circle):
    """Nome da magia real para (elemento, circulo), ou None."""
    return ELEMENT_SPELLS.get(element_name, {}).get(circle)


def defensive_for(key):
    """dict {name, tier, pts, desc} do efeito defensivo (slot 1 de armadura/escudo), ou None."""
    return DEFENSIVE_EFFECTS.get(key)


CIRCLE_LABEL = {0: "Truque", 1: "1o Circulo", 2: "2o Circulo", 3: "3o Circulo",
                4: "4o Circulo", 5: "5o Circulo"}
