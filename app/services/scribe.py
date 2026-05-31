"""Logica do Escriba: o que um personagem pode TRANSCREVER em pergaminho.

Por enquanto cuida da contribuicao da MARCA DRACONICA p/ a lista de transcricao:
  - sem marca: nada.
  - com Talento Potente: TODA a lista da marca (qualquer circulo).
  - sem Potente: so as magias da marca ate o MAIOR circulo das classes do personagem
    (o teto natural de slots) -- ex.: Guerreiro Arcano 1/3 trava no 4o circulo.

(A contribuicao das CLASSES -- cada lista ate o circulo da classe -- entra depois, ao montar a
lista completa do Escriba.)
"""
from app.services import spellcasting, dragonmarks, spells

# Classe Arcana -> nome exato da subclasse conjuradora (de onde saem as magias dela).
ARCANE_SUBCLASS = {"ladino": "Arcane Trickster", "guerreiro": "Eldritch Knight"}

# Escola da magia (ingles, como no catalogo) -> elemento exigido (alem de Energia) p/ o pergaminho.
SCHOOL_ELEMENT = {
    "Evocation": "Fogo", "Transmutation": "Veneno", "Necromancy": "Necrotico",
    "Abjuration": "Radiante", "Conjuration": "Acido", "Divination": "Trovao",
    "Enchantment": "Psiquico", "Illusion": "Gelo",
}
SCHOOL_BY_ELEMENT = {el: sch for sch, el in SCHOOL_ELEMENT.items()}

# Tier dos COMPONENTES (Energia + elemento) HARDCODADO por circulo do pergaminho (o jogador nao
# escolhe o tier). Escala de material = 5 tiers (sem comum): T1->circulos 1-4, T2->5-6, T3->7,
# T4->8, T5->9 (cantrip nao vira pergaminho).
CIRCLE_MAT_TIER = {1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 3, 8: 4, 9: 5}
SCHOOL_PT = {
    "Evocation": "Evocacao", "Transmutation": "Transmutacao", "Necromancy": "Necromancia",
    "Abjuration": "Abjuracao", "Conjuration": "Conjuracao", "Divination": "Adivinhacao",
    "Enchantment": "Encantamento", "Illusion": "Ilusao",
}


def mark_circle_cap(classes):
    """Maior circulo entre as classes do personagem (o teto sem Potente). 0 se nao conjura."""
    return spellcasting.highest_overall(spellcasting.breakdown(classes))


def mark_transcribe_spells(mark, classes, has_potent):
    """[(circulo, nome)] das magias da marca que ENTRAM na lista de transcricao.

    mark: chave da marca (ou None). classes: lista crua [{class,levels,arcane}]. has_potent: bool.
    """
    if not mark:
        return []
    mark_list = dragonmarks.mark_spells(mark)     # [(circulo, nome)] -- as 9 da marca
    if has_potent:
        return mark_list                          # Potente: lista completa
    cap = mark_circle_cap(classes)                # senao: trava no maior circulo das classes
    return [(circle, name) for (circle, name) in mark_list if circle <= cap]


def transcribe_list(character):
    """Lista de transcricao do personagem, SEPARADA por fonte. Cada fonte traz seu proprio teto:
      - cada CLASSE conjuradora: a lista-base ate o circulo da classe;
      - LADINO/GUERREIRO Arcano: a subclasse (Arcane Trickster / Eldritch Knight) ate o circulo;
      - a MARCA: pela regra do Potente (lista toda) ou ate o maior circulo das classes.
    Retorna [{source, detail, kind, limit, circle, spells:[(circulo,nome)]}].
    """
    groups = []
    for r in spellcasting.breakdown(character.classes):
        circ = r["circle"]
        if circ <= 0:
            continue
        if r["arcane"] and r["class"] in ARCANE_SUBCLASS:
            sub = ARCANE_SUBCLASS[r["class"]]
            groups.append({
                "source": f"{r['label']} Arcano", "detail": sub, "kind": "subclasse",
                "circle": circ, "limit": f"ate {circ}o circulo",
                "spells": spells.for_subclass(sub, circ),
            })
        else:
            groups.append({
                "source": r["label"], "detail": "", "kind": "classe",
                "circle": circ, "limit": f"ate {circ}o circulo",
                "spells": spells.for_class(r["class"], circ),
            })
    if character.mark:
        msp = mark_transcribe_spells(character.mark, character.classes, character.has_potent)
        limit = "Potente: lista toda" if character.has_potent \
            else f"ate {mark_circle_cap(character.classes)}o circulo das classes"
        groups.append({
            "source": dragonmarks.label(character.mark), "detail": "marca", "kind": "marca",
            "circle": None, "limit": limit, "spells": msp,
        })
    return groups


def max_scroll_circle(character):
    """Teto de circulo p/ forjar um pergaminho (limite de UPCAST): o maior spell slot geral; o
    Talento Potente garante pelo menos o 5o circulo (mesmo sem conjurar)."""
    base = spellcasting.overall_spell_slot(character.classes)
    return max(base, 5) if character.has_potent else base


def scribable_spells(character, school, circulo):
    """[(circulo_da_magia, nome)] que o personagem pode TRANSCREVER num pergaminho de dada escola
    ate o circulo escolhido (upcast: magia de nivel <= circulo). Une as fontes da transcricao
    (cada uma ja com seu teto), filtra por escola + nivel, dedupe por nome. Ordena do maior nivel."""
    seen = {}
    for g in transcribe_list(character):
        for lvl, name in g["spells"]:
            if name not in seen and lvl <= circulo and spells.school_of(name) == school:
                seen[name] = lvl
    return sorted(((lvl, name) for name, lvl in seen.items()), key=lambda x: (-x[0], x[1].lower()))
