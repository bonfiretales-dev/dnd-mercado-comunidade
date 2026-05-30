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

# efeito defensivo do SLOT 1 (alternativa ao bonus). 'kinds' = tipos de item em que pode
# entrar (pre-requisito). Hoje so temos arma/armadura/escudo; quando o Joalheiro/Alfaiate
# trouxerem anel/bota/capa/luvas/tatuagem, basta declarar os 'kinds' do efeito.
DEFENSIVE_EFFECTS = {
    "crit": {
        "name": "Imunidade a Critico", "tier": 2, "pts": 6,
        "kinds": ("armadura", "escudo"),
        "desc": "Acertos criticos contra voce viram acertos normais.",
    },
}

# efeito especial de SLOT 2 por ELEMENTO (alem de dados/resistencia).
# Evasao de Magia: so para o elemento Energia, SO em armadura, item tier 4+, 4 pontos.
SLOT2_SPECIAL = {
    "Energia": {
        "key": "evasion", "name": "Evasao de Magia", "tier": 4, "pts": 4,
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
    """(nome, desc) da magia do elemento, ou None (ex.: Normal)."""
    return ELEMENT_SPELL.get(element_name)


def defensive_for(key):
    """dict {name, tier, pts, desc} do efeito defensivo (slot 1 de armadura/escudo), ou None."""
    return DEFENSIVE_EFFECTS.get(key)


CIRCLE_LABEL = {0: "Truque", 1: "1o Circulo", 2: "2o Circulo", 3: "3o Circulo",
                4: "4o Circulo", 5: "5o Circulo"}
