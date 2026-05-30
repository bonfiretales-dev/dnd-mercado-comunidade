"""Marcas Draconicas do EFA (Eberron: Forge of the Artificer) - versao TALENTO (feat das regras 2024).

Cada marca adiciona 9 magias a lista do personagem (2 de 1o ate 4o circulo + 1 de 5o = "Spells of
the Mark"). O personagem so pode ter UMA marca. Os dados (dragonmarks.json) foram extraidos do
5etools (src3, feats.json, source=EFA) e validados: toda magia da marca existe no spells_catalog.json.

NB: e a lista do EFA, nao a do ERLW (que era de subraca/especie e tem magias diferentes).
"""
import json
import os

_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "dragonmarks.json",
)
try:
    with open(_PATH, encoding="utf-8") as _f:
        MARKS = json.load(_f)          # {key: {"name","house","spells":{"1":[...],...,"5":[...]}}}
except (OSError, ValueError):
    MARKS = {}

MARK_ORDER = sorted(MARKS)             # chaves em ordem alfabetica (detection, finding, ...)


def label(mark_key):
    """'Mark of Healing' a partir de 'healing'. '' se invalida/sem marca."""
    m = MARKS.get(mark_key)
    return m["name"] if m else ""


def house(mark_key):
    m = MARKS.get(mark_key)
    return m["house"] if m else ""


def mark_spells(mark_key):
    """[(nivel, nome)] das 9 magias da marca, ordenado por nivel. [] se sem marca/invalida."""
    m = MARKS.get(mark_key)
    if not m:
        return []
    return [(int(lvl), sp) for lvl in ("1", "2", "3", "4", "5") for sp in m["spells"].get(lvl, [])]
