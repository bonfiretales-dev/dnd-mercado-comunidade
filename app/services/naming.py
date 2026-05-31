"""Nome adjetival dos itens forjados (camada de flavor).

Um item forjado herda o nome-base do `BaseTemplate` (ex.: "Espada Longa") e ganha
um adjetivo do material com que foi feito (ex.: "Espada Longa ferrea"). Se depois
for encantado, ganha um 2o adjetivo do elemento do encanto (ex.: "... flamejante").

A concordancia de genero usa `base_template.gender` ("f"|"m"), porque em PT o
adjetivo concorda com o substantivo: Espada(f) -> "ferrea"; Machado(m) -> "ferreo".
"""

# Adjetivo do ENCANTAMENTO por elemento. Par (masc, fem) quando varia com genero;
# string unica quando e invariavel (flamejante serve p/ ambos). None = sem adjetivo.
ELEMENT_ADJECTIVE = {
    "Eletrico":  ("eletrico", "eletrica"),
    "Fogo":      "flamejante",
    "Gelo":      "glacial",
    "Acido":     ("corrosivo", "corrosiva"),
    "Veneno":    ("peconhento", "peconhenta"),
    "Necrotico": ("necrotico", "necrotica"),
    "Radiante":  "radiante",
    "Psiquico":  ("psiquico", "psiquica"),
    "Trovao":    "trovejante",
    "Energia":   ("arcano", "arcana"),
    "Normal":    None,
}

# Adjetivo do MATERIAL (metal/base) com que o item e feito. Mesmo esquema de par/str.
# Materiais fora da tabela caem no fallback "de <nome>" (ex.: "de abeto").
MATERIAL_ADJECTIVE = {
    "Ferro":  ("ferreo", "ferrea"),
    "Aco":    "de aco",
    "Cobre":  ("cobreado", "cobreada"),
    "Ouro":   ("dourado", "dourada"),
    "Prata":  ("prateado", "prateada"),
    "Bronze": ("bronzeo", "bronzea"),
}

# Kinds com nome SIMPLES (sem adjetivo de material) — vestiveis do Coureiro. O elemento/
# material aparece no inventario (made_of + tag); o nome do item fica curto: "Luvas", "Mascara".
SIMPLE_NAME_KINDS = {"mascara", "chapeu", "luvas", "botas", "cinto", "bracadeira",
                     "capa", "asas", "manto", "roupa", "tabardo", "carta", "simbolo",
                     "cajado", "varinha", "colar", "broche", "brinco", "lente",
                     "oculos", "tiara", "anel", "corrente", "druidico",
                     "bomba", "municao", "granada", "flecha", "pocao"}


def _agree(adjective, gender):
    """Resolve um adjetivo (par masc/fem ou string invariavel) p/ a forma do genero.

    ("ferreo","ferrea"), "m" -> "ferreo" ; ("ferreo","ferrea"), "f" -> "ferrea"
    "flamejante", qualquer genero -> "flamejante" ; None -> "".
    """
    if not adjective:
        return ""
    if isinstance(adjective, tuple):
        return adjective[1] if gender == "f" else adjective[0]
    return adjective


def material_adjective(material):
    """Adjetivo do material (concorda com genero via _agree no build_item_name).

    Devolve o valor cru da tabela (par ou str). Fallback: 'de <nome minusculo>'.
    """
    if material is None:
        return None
    return MATERIAL_ADJECTIVE.get(material.name, f"de {material.name.lower()}")


def enchant_adjective(enchantment):
    """Adjetivo do encanto, a partir do elemento do Enchantment. None se ausente."""
    if enchantment is None or enchantment.element is None:
        return None
    return ELEMENT_ADJECTIVE.get(enchantment.element.name)


# ================================================================== #
#  >>> PONTO DE CONTRIBUICAO DO USUARIO  (modo learning) <<<         #
#  Como compor o nome adjetival do item, com concordancia de genero. #
#  Trade-offs (veja a conversa): adjetivos invariaveis (flamejante,   #
#  glacial) vs. variaveis (dourado/dourada); de qual material vem o   #
#  adjetivo (o metal neutro? o especifico?); o que fazer com Normal   #
#  (sem adjetivo). Edite a vontade — ha um default funcional abaixo.  #
# ================================================================== #
def build_item_name(base_template, neutral_material, specific_material=None, enchantment=None):
    """Monta o nome final do item forjado.

    Pecas disponiveis:
      base    = base_template.name_clean              -> "Espada Longa"
      gender  = base_template.gender                  -> "f" | "m"
      mat_adj = material_adjective(neutral_material)  -> par (m,f) ou str (o metal)
      enc_adj = enchant_adjective(enchantment)        -> str invariavel ou None
      _agree(adj, gender)                             -> resolve par/str p/ o genero

    Objetivo: "Espada Longa ferrea" e, se encantada, "Espada Longa ferrea flamejante".
    O `specific_material` esta disponivel caso voce prefira tirar o adjetivo dele
    (afinidade elemental) em vez do metal neutro.

    >>> Implemente a composicao do jeito que quiser. <<<
    """
    base = base_template.name_clean or base_template.name
    gender = base_template.gender or "m"
    parts = [base]
    # vestiveis (Coureiro) usam nome simples ("Luvas"); os demais ganham o adjetivo do material
    if base_template.kind not in SIMPLE_NAME_KINDS:
        mat = _agree(material_adjective(neutral_material), gender)
        if mat:
            parts.append(mat)
    enc = _agree(enchant_adjective(enchantment), gender)
    if enc:
        parts.append(enc)
    return " ".join(parts)
# ================================================================== #
#  <<< FIM DO PONTO DE CONTRIBUICAO >>>                              #
# ================================================================== #


def forge_element_id(neutral, specific, reagent):
    """Elemento do item forjado. Prefere o elemento *nao-Normal* do reagente (que
    carrega a afinidade elemental, ex.: Erva da Lua -> Radiante), caindo para o
    especifico e por fim o neutro. None se todos forem Normal/ausentes."""
    for mat in (reagent, specific, neutral):
        if mat and mat.element and (mat.element.name or "").lower() != "normal":
            return mat.element_id
    return None


def enchant_flavor(choices):
    """Texto narrativo/sensorial do item encantado, a partir dos efeitos escolhidos.

    Cada efeito pode ter seu proprio elemento. `choices` = o build normalizado
    {bonus, defensive, dice, dice_element, resist, resist_element, evasion,
    spell_element, spell_circle, elements}.
    """
    from app.services.enchant_data import SENSORY_FLAVOR, enchant_spell, defensive_for
    elements = choices.get("elements") or []
    primary = (choices.get("spell_element") or choices.get("resist_element")
               or choices.get("dice_element") or (elements[0] if elements else "Normal"))
    parts = []
    sensory = SENSORY_FLAVOR.get(primary)
    if sensory:
        parts.append(f"O item {sensory}.")
    from app.services.enchant_rules import FOCUS_KINDS
    bonus = int(choices.get("bonus") or 0)
    if bonus:
        if choices.get("kind") == "arma":
            parts.append(f"Linhas de poder (+{bonus}) o deixam visivelmente mais preciso e mortal.")
        elif choices.get("kind") in FOCUS_KINDS:   # foco: o bonus e de ataque magico e CD
            parts.append(f"Runas de canalizacao (+{bonus} de ataque magico e CD) tornam suas magias mais certeiras.")
        else:   # vestivel/armadura: o bonus e de CA (protecao), nao de acerto
            parts.append(f"Reforcos arcanos (+{bonus} de CA) o tornam mais resistente e protetor.")
    if choices.get("dice"):
        parts.append(f"Faiscas de {(choices.get('dice_element') or '').lower()} "
                     f"({choices['dice']}d6) percorrem cada golpe.")
    if choices.get("resist"):
        parts.append(f"Uma aura discreta protege contra "
                     f"{(choices.get('resist_element') or '').lower()}.")
    if choices.get("evasion"):
        parts.append("Um campo arcano sutil desvia magias que mirariam seu corpo.")
    if choices.get("spell_circle") is not None and choices.get("spell_element"):
        sp = enchant_spell(choices["spell_element"], choices["spell_circle"])
        if sp:
            parts.append(f"Em um sussurro, canaliza a magia {sp}.")
    dkey = choices.get("defensive")
    if dkey:
        df = defensive_for(dkey)
        if df:
            parts.append(f"Runas de protecao concedem {df['name']}.")
    return " ".join(parts)
