"""Conjuracao por classe (base do Escriba): dado o multiclasse do personagem, diz o
*circulo* (nivel de magia) mais alto que CADA classe alcanca -- separado, sem misturar.

Regra (decisao do usuario): "maior por classe, sem misturar". Cada classe calcula seu
circulo mais alto como se fosse unica (pela tabela do seu tipo de conjurador); o resultado
e um array {classe -> circulo}, um item por classe que o personagem tiver. Ex.: Feiticeiro 13
+ Paladino 5 -> [{feiticeiro: 7}, {paladino: 2}] (magias diferentes, listas diferentes).

NAO somamos niveis de conjurador (nao e o multiclasse 5e oficial): o Escriba escreve de cada
lista no circulo daquela classe.

Tipos de conjurador:
  - pleno  (x1):   Mago, Clerigo, Druida, Feiticeiro, Bardo, Mistico/Warlock
  - meio   (x1/2): Paladino, Cacador (ranger), Artifice, + Ladino Arcano
  - 1/3:           Guerreiro Arcano
  - nao conjura:   Barbaro, Monge, Ladino (base), Guerreiro (base)
O flag "arcano" do Ladino/Guerreiro liga a conjuracao (Ladino Arcano = meio; Guerreiro Arcano = 1/3).
"""

# Ordem de exibicao + rotulo legivel das 13 classes.
CLASS_ORDER = [
    "artifice", "barbaro", "bardo", "cacador", "clerigo", "druida", "feiticeiro",
    "guerreiro", "ladino", "mago", "mistico", "monge", "paladino",
]
LABELS = {
    "artifice": "Artifice", "barbaro": "Barbaro", "bardo": "Bardo", "cacador": "Cacador",
    "clerigo": "Clerigo", "druida": "Druida", "feiticeiro": "Feiticeiro",
    "guerreiro": "Guerreiro", "ladino": "Ladino", "mago": "Mago", "mistico": "Mistico",
    "monge": "Monge", "paladino": "Paladino",
}

# Classes cujo "arcano?" decide se conjuram (subclasse Arcano).
ARCANE_CLASSES = {"ladino", "guerreiro"}

# Tipo-base (sem o flag arcano). Ladino/Guerreiro ficam "nao" ate o flag ligar.
BASE_CASTER = {
    "mago": "pleno", "clerigo": "pleno", "druida": "pleno", "feiticeiro": "pleno",
    "bardo": "pleno", "mistico": "pleno",
    "paladino": "meio", "cacador": "meio", "artifice": "meio",
    "barbaro": "nao", "monge": "nao", "ladino": "nao", "guerreiro": "nao",
}
TYPE_LABEL = {"pleno": "Conjurador pleno", "meio": "Meio-conjurador",
              "umterco": "1/3 conjurador", "nao": "Nao conjura"}

# Circulo (nivel de magia) MAIS ALTO por nivel da classe (1..20). Indice = nivel; 0 = sem magia.
# Pleno: 9o circulo no nv17 (== onde o Warlock alcanca 9o via Mystic Arcanum).
# Meio:  5o circulo no nv17 (Paladino/Cacador). 1/3: 4o circulo no nv19 (Cavaleiro Arcano).
CIRCLE = {
    "pleno":   [0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 9, 9],
    "meio":    [0, 0, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5],
    "umterco": [0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 4, 4],
    "nao":     [0] * 21,
}

# Pact Magic do Warlock/Mistico: maior circulo de slot por nivel de warlock. SEPARADO da soma
# multiclasse (anotado p/ depois). Trava no 5o circulo a partir do nivel 9.
PACT = [0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5]

MAX_TOTAL_LEVELS = 20


def caster_type(class_key, arcane=False):
    """Tipo de conjurador da classe, ja considerando o flag 'arcano' do Ladino/Guerreiro."""
    if arcane and class_key == "ladino":
        return "meio"        # Ladino Arcano = meio-conjurador (regra do usuario)
    if arcane and class_key == "guerreiro":
        return "umterco"     # Guerreiro Arcano = 1/3 conjurador
    return BASE_CASTER.get(class_key, "nao")


def highest_circle(class_key, levels, arcane=False):
    """Circulo (nivel de magia) mais alto que ESSA classe alcanca sozinha no nivel dado. 0 = nenhum."""
    lv = max(0, min(int(levels or 0), 20))
    return CIRCLE[caster_type(class_key, arcane)][lv]


def breakdown(classes):
    """Array por classe: um dict {class,label,levels,arcane,type,circle} por classe com nivel>0.
    'classes' e a lista crua [{"class","levels","arcane"}] guardada no personagem."""
    out = []
    for c in classes or []:
        key = c.get("class")
        if key not in BASE_CASTER:
            continue
        lv = max(0, min(int(c.get("levels") or 0), 20))
        if lv <= 0:
            continue
        arc = bool(c.get("arcane")) and key in ARCANE_CLASSES
        t = caster_type(key, arc)
        out.append({
            "class": key, "label": LABELS[key], "levels": lv, "arcane": arc,
            "type": t, "type_label": TYPE_LABEL[t], "circle": CIRCLE[t][lv],
        })
    return out


def total_levels(classes):
    return sum(max(0, int((c.get("levels") or 0))) for c in (classes or []))


def highest_overall(rows):
    """Maior circulo entre as classes (conveniencia; NAO substitui o array por classe)."""
    return max((r["circle"] for r in rows), default=0)


def multiclass_caster_level(classes):
    """Nivel de conjurador MULTICLASSE pela regra de SOMA do D&D, p/ o 'maior spell slot geral'.
    Soma: pleno = nivel; meio = nivel//2 (Artifice arredonda p/ CIMA, errata); 1/3 = nivel//3.
    O Mistico/Warlock fica de FORA (Pact Magic e separado). A marca nao entra."""
    full = half = artif = third = 0
    for c in classes or []:
        key = c.get("class")
        if key == "mistico":                 # Warlock: Pact Magic separado, fora da soma
            continue
        lv = max(0, min(int(c.get("levels") or 0), 20))
        t = caster_type(key, bool(c.get("arcane")))
        if t == "pleno":
            full += lv
        elif t == "meio":
            if key == "artifice":
                artif += lv                  # Artifice arredonda p/ cima (somado a parte)
            else:
                half += lv                   # Paladino/Cacador/Ladino Arcano: somam e //2
        elif t == "umterco":
            third += lv
    return full + half // 2 + (artif + 1) // 2 + third // 3


def overall_spell_slot(classes):
    """'Maior spell slot geral': maior circulo de slot pela soma multiclasse (sem Warlock/marca)."""
    return CIRCLE["pleno"][min(multiclass_caster_level(classes), 20)]


def warlock_pact_slot(classes):
    """Maior circulo do Pact Magic do Mistico/Warlock (SEPARADO; anotado p/ depois). 0 se nao tem."""
    lv = sum(max(0, int(c.get("levels") or 0)) for c in (classes or []) if c.get("class") == "mistico")
    return PACT[min(lv, 20)]
