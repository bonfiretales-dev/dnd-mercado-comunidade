"""Catalogo de magias (spells_catalog.json) carregado em memoria + consultas p/ o Escriba.

Gerado por seed/parse_spells.py a partir do Spells.csv. Cada magia:
  {name, level (0=truque..9), school, ritual, classes:[chaves], subclasses:[{sub,parent}]}.
"""
import json
import os

_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "spells_catalog.json",
)
try:
    with open(_PATH, encoding="utf-8") as _f:
        CATALOG = json.load(_f)
except (OSError, ValueError):
    CATALOG = []

BY_NAME = {s["name"]: s for s in CATALOG}   # indice por nome (escola/nivel da magia)


def school_of(name):
    """Escola (ingles, ex.: 'Necromancy') da magia, ou None."""
    s = BY_NAME.get(name)
    return s["school"] if s else None


def level_of(name):
    """Circulo (0=truque..9) da magia, ou None."""
    s = BY_NAME.get(name)
    return s["level"] if s else None


def for_class(class_key, max_level=9):
    """[(circulo, nome)] das magias cuja lista-base inclui 'class_key', ate max_level. Ordenado."""
    out = [(s["level"], s["name"]) for s in CATALOG
           if s.get("level") is not None and s["level"] <= max_level and class_key in s.get("classes", [])]
    return sorted(out, key=lambda x: (x[0], x[1].lower()))


def for_subclass(sub_name, max_level=9):
    """[(circulo, nome)] das magias concedidas pela subclasse 'sub_name' (ex.: 'Eldritch Knight'),
    ate max_level. Usa o nome exato da subclasse, entao ignora homebrew de mesmo pai."""
    out = [(s["level"], s["name"]) for s in CATALOG
           if s.get("level") is not None and s["level"] <= max_level
           and any(x.get("sub") == sub_name for x in s.get("subclasses", []))]
    return sorted(out, key=lambda x: (x[0], x[1].lower()))
