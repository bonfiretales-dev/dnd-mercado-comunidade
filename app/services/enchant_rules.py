"""Regras do Encantador: o que cada raridade (tier) libera por slot, pontos e custo.

Modelo "hibrido": a tabela por raridade de `Encantamento e Slot.xlsx` define o TETO de cada
slot por tier/tipo; os PONTOS (design do usuario) sao a economia visivel; atunamento +2 ao teto.

ELEMENTOS: o item EXPOE todos os elementos dos seus materiais (um array). Cada slot escolhe
UM efeito ligado a UM desses elementos, INDEPENDENTEMENTE (ex.: armadura com Radiante+Energia
pode ter Resistencia a Energia no slot 2 e o truque Luz, de Radiante, no slot 3). Por isso o
elemento vai EMBUTIDO no token de cada opcao, em vez de um seletor global.

Os 3 slots (cada um e UMA escolha = um token):
  1. slot1 -> bonus FISICO ('b1'/'b2'/'b3': arma = acerto e dano; vestivel = CA) OU, so em
     armadura/escudo, um efeito defensivo (chave de DEFENSIVE_EFFECTS, ex.: 'crit').
  2. slot2 -> arma: 'd:<Elemento>:<n>' (n dados); vestivel: 'r:<Elemento>' (resistencia) ou
     'evasion' (Evasao de Magia: so armadura, Energia, tier 4).
  3. spell -> 's:<Elemento>:<circulo>' (magia do elemento no circulo). Normal nao da magia.
"""
from app.services import enchant_data

# ----------------------------- PESOS DE PONTOS ----------------------------- #
PT_DADO = 3
PT_BONUS_ARMA = {1: 3, 2: 10, 3: 20}     # +1/+2/+3 FISICO em arma (acerto e dano)
PT_BONUS_VEST = {1: 6, 2: 20, 3: 24}     # +1/+2/+3 de CA em armadura/escudo
PT_RESIST = 4
PT_EVASION = 4
PT_SPELL = {0: 2, 1: 3, 2: 6, 3: 10, 4: 14, 5: 20}
PT_ATTUNE = 2

# Teto de pontos por tier: (SEM atunamento, COM atunamento). Derivado da CONTA teorica (custo do item
# fisico/defensivo MAXIMO de cada tier entre espada/armadura/escudo/cajado):
#   SEM atun  = item fisico cheio do tier (sem magia).
#   COM atun  = SEM atun * 1.25 (atunamento sobe o teto 25%; a magia mantem o custo por circulo e usa
#               essa folga -- magia alta troca 1 degrau de fisico).
# Ancoras (usuario): T2 espada +1/1d6 e armadura mizium (crit+evasao); T3 +2/2d6; T5 +3/3d6.
POINTS_CEILING = {
    1: (3, 4), 2: (10, 13), 3: (16, 20), 4: (24, 30), 5: (29, 36),
}

ENCHANT_COST = {  # aba "Encantadores" do Crafting.xlsx (T1=incomum menor .. T5=muito raro menor)
    1: (80, 1000), 2: (260, 2000), 3: (670, 4000),
    4: (2170, 9000), 5: (2960, 12000),
}
# Lucro do encanto por tier (Valor de venda - Materiais - Insumos da aba Encantadores). Igual ao
# lucro do forjado e da municao -> regra de 3 1:1: o encanto de municao/flecha SOMA este lucro ao
# lote base (em vez de substituir pelo valor de uma arma). lote +N = base + insumos + lucro.
ENCHANT_PROFIT = {1: 250, 2: 400, 3: 650, 4: 800, 5: 1000}

RARITY_NAME = {
    1: "Incomum Menor", 2: "Incomum Maior", 3: "Raro Menor",
    4: "Raro Maior", 5: "Muito Raro Menor",
}

WEARABLE_KINDS = ("armadura", "escudo", "elmo", "manoplas")   # armadura metalica do Ferreiro (CA)
AMMO_KINDS = ("municao", "flecha")   # municao/flecha: encanto SO de bonus de arma (+1/+2/+3), em lote
# focos de conjuracao: encantados COMO ARMA, mas o slot 1 e BONUS MAGICO (+N de ataque magico e CD,
# custo 3/10/20 = PT_BONUS_ARMA, que bonus_points ja devolve por nao serem WEARABLE_KINDS).
FOCUS_KINDS = ("cajado", "varinha", "carta", "simbolo", "druidico")
SPELL_CIRCLE = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5}  # tier -> maior circulo (incomum menor = 1o)
# bonus de municao por tier (aba "Encantamento", secao Municao), descido um degrau com a escada.
AMMO_MAX_BONUS = {1: 1, 2: 2, 3: 2, 4: 3, 5: 3}


def enchant_cost(tier):
    return ENCHANT_COST.get(max(1, min(5, tier or 1)), ENCHANT_COST[1])


def ceiling(tier, attunement):
    no_slot, with_slot = POINTS_CEILING.get(max(1, min(5, tier or 1)), (4, 6))
    return with_slot if attunement else no_slot


def bonus_points(bonus, kind):
    # O ESCUDO usa o custo de bonus de ARMA (3/10/20), mesmo sendo bonus de CA (mais barato que a
    # armadura). Armadura/elmo/manoplas usam o custo de CA (6/20/24); arma usa o de arma.
    vest = kind in WEARABLE_KINDS and kind != "escudo"
    table = PT_BONUS_VEST if vest else PT_BONUS_ARMA
    return table.get(int(bonus or 0), 0)


def parse_slot1(slot1):
    """Token -> (bonus_int, defensive_key|None)."""
    s = (slot1 or "").strip()
    if s[:1] == "b" and s[1:].isdigit():
        return int(s[1:]), None
    if s in enchant_data.DEFENSIVE_EFFECTS:
        return 0, s
    return 0, None


def parse_slot2(slot2):
    """Token -> dict {dice, dice_element, resist, resist_element, evasion}.
    'd:<El>:<n>' = dados; 'r:<El>' = resistencia; 'evasion' = evasao; '' = nada."""
    out = {"dice": 0, "dice_element": None, "resist": False, "resist_element": None,
           "evasion": False}
    s = (slot2 or "").strip()
    if s == "evasion":
        out["evasion"] = True
        return out
    parts = s.split(":")
    if len(parts) == 3 and parts[0] == "d" and parts[2].isdigit():
        out["dice"] = int(parts[2]); out["dice_element"] = parts[1]
    elif len(parts) == 2 and parts[0] == "r":
        out["resist"] = True; out["resist_element"] = parts[1]
    return out


def parse_spell(spell):
    """Token 's:<El>:<circulo>' -> (element, circle) ou (None, None)."""
    parts = (spell or "").strip().split(":")
    if len(parts) == 3 and parts[0] == "s" and parts[2].lstrip("-").isdigit():
        return parts[1], int(parts[2])
    return None, None


def evasion_possible(kind, tier, elements):
    """Evasao de Magia disponivel? So armadura, com Energia entre os elementos, tier 4+."""
    sp = enchant_data.SLOT2_SPECIAL.get("Energia")
    return (bool(sp) and kind in sp["kinds"]
            and max(1, min(5, tier or 1)) >= sp["tier"]
            and "Energia" in (elements or []))


def allowed(kind, tier):
    """Tetos por slot p/ (kind, tier). Os ELEMENTOS sao tratados pela camada de opcoes
    (cada opcao ja embute o elemento); aqui so vem os limites numericos/booleanos."""
    t = max(1, min(5, tier or 1))
    spell_circle = SPELL_CIRCLE[t]
    if kind in AMMO_KINDS:
        # municao/flecha: so o bonus de arma (lote). Sem dados/magia (a municao nao tem elemento);
        # sem teto de pontos (o cap de bonus por tier ja e a trava).
        return {"max_bonus": AMMO_MAX_BONUS[t], "max_dice": 0, "resist": False,
                "spell": False, "max_circle": -1, "defensives": []}
    if kind == "arma" or kind in FOCUS_KINDS:   # foco = como arma (slot 1 vira bonus MAGICO no rotulo)
        dice = {1: 1, 2: 2, 3: 2, 4: 3, 5: 3}[t]
        return {"max_bonus": {1: 1, 2: 2, 3: 2, 4: 3, 5: 3}[t],
                "max_dice": dice, "resist": False,
                "spell": True, "max_circle": spell_circle, "defensives": []}
    max_bonus = ({1: 1, 2: 1, 3: 2, 4: 3, 5: 3}[t] if kind == "escudo"
                 else {1: 0, 2: 1, 3: 1, 4: 2, 5: 3}[t])
    defensives = [k for k, d in enchant_data.DEFENSIVE_EFFECTS.items()
                  if t >= d["tier"] and kind in d.get("kinds", WEARABLE_KINDS)]
    return {"max_bonus": max_bonus, "max_dice": 0, "resist": t >= 2,
            "spell": True, "max_circle": spell_circle, "defensives": defensives}


def points_of(choices, kind):
    """Soma de pontos. `choices`: {slot1, slot2, spell}."""
    pts = 0
    bonus, dkey = parse_slot1(choices.get("slot1"))
    if bonus:
        pts += bonus_points(bonus, kind)
    elif dkey:
        pts += enchant_data.DEFENSIVE_EFFECTS[dkey]["pts"]
    s2 = parse_slot2(choices.get("slot2"))
    pts += s2["dice"] * PT_DADO
    if s2["resist"]:
        pts += PT_RESIST
    if s2["evasion"]:
        pts += PT_EVASION
    _, circle = parse_spell(choices.get("spell"))
    if circle is not None and circle >= 0:
        pts += PT_SPELL.get(circle, 0)
    return pts


def validate(choices, kind, tier, attunement, elements):
    """Devolve lista de erros (vazia = ok). `elements` = array de elementos do item."""
    a = allowed(kind, tier)
    elements = elements or []
    errs = []
    bonus, dkey = parse_slot1(choices.get("slot1"))
    if bonus and bonus > a["max_bonus"]:
        errs.append(f"Bonus acima do permitido para {RARITY_NAME[tier]} (max +{a['max_bonus']}).")
    if dkey and dkey not in a["defensives"]:
        d = enchant_data.DEFENSIVE_EFFECTS[dkey]
        errs.append(f"'{d['name']}' so em armadura/escudo de tier {d['tier']}+.")
    s2 = parse_slot2(choices.get("slot2"))
    if s2["dice"]:
        if (kind != "arma" and kind not in FOCUS_KINDS) or s2["dice"] > a["max_dice"]:
            errs.append(f"Dados de dano acima do permitido (max {a['max_dice']}d6).")
        if s2["dice_element"] not in elements:
            errs.append("Elemento de dano nao esta entre os do item.")
    if s2["resist"]:
        if not a["resist"]:
            errs.append("Resistencia nao disponivel nessa raridade.")
        if s2["resist_element"] not in elements:
            errs.append("Elemento de resistencia nao esta entre os do item.")
    if s2["evasion"] and not evasion_possible(kind, tier, elements):
        errs.append("Evasao de Magia so em armadura tier 4+ com Energia.")
    el, circle = parse_spell(choices.get("spell"))
    if circle is not None and circle >= 0:
        if el not in elements:
            errs.append("Elemento da magia nao esta entre os do item.")
        elif not enchant_data.spell_for(el):
            errs.append("Esse elemento nao concede magia.")
        elif circle > a["max_circle"]:
            errs.append(f"Circulo de magia acima do permitido (max {a['max_circle']}).")
    if kind not in AMMO_KINDS:   # municao/flecha nao usam teto de pontos (so o cap de bonus)
        pts = points_of(choices, kind)
        cap = ceiling(tier, attunement)
        if pts > cap:
            errs.append(f"Pontos {pts} acima do teto {cap}"
                        + (" (com atunamento)" if attunement else "") + ".")
    return errs
