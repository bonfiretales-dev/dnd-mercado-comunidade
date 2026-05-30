"""Parser do Spells.csv -> catalogo normalizado de magias (base do Escriba).

Cada magia vira: nome, nivel (0=truque .. 9), escola, ritual(bool) e DE QUEM E:
  - classes:    classes-base (colunas Classes + Optional/Variant Classes), mapeadas p/ as
                chaves do jogo (Wizard->mago, ...), edicao descartada e duplicatas unidas.
  - subclasses: coluna Subclasses, cada uma {sub, parent} (parent = classe-pai mapeada).
                Ex.: "Eldritch Knight (PHB'24) Fighter" -> {"sub":"Eldritch Knight","parent":"guerreiro"}.

Por que classes e subclasses SEPARADAS (e nao um merge achatado): subclasses como
"Arcana (SCAG) Cleric" ou "Sanguine Thief Rogue" copiam ~toda a lista do Mago; achatar p/ a
classe-pai faria quase toda magia "virar" de clerigo/ladino/etc. Mantendo separado, o Escriba
decide depois (ex.: Guerreiro Arcano = subclasse Eldritch Knight; Ladino Arcano = Arcane Trickster).

A descricao (Text/At Higher Levels) e ignorada de proposito.

Rode:  python -m seed.parse_spells          (escreve spells_catalog.json + resumo)
"""
import csv
import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "Spells.csv")
OUT_PATH = os.path.join(ROOT, "spells_catalog.json")

# Classe (ingles) -> chave do jogo (as 13). Homebrew (Tamer, Monster Hunter) fica com o nome cru.
CLASS_MAP = {
    "Wizard": "mago", "Sorcerer": "feiticeiro", "Bard": "bardo", "Druid": "druida",
    "Cleric": "clerigo", "Warlock": "mistico", "Artificer": "artifice", "Ranger": "cacador",
    "Paladin": "paladino", "Fighter": "guerreiro", "Rogue": "ladino", "Monk": "monge",
    "Barbarian": "barbaro",
}
LEVEL_WORDS = {"Cantrip": 0}

# As 13 chaves do jogo == valores do CLASS_MAP. Qualquer dono fora disso (homebrew como
# "Tamer"/"Monster Hunter") e descartado: 0 magias se perdem (toda magia deles tem dono padrao).
USER_CLASSES = frozenset(CLASS_MAP.values())


def class_key(name):
    """Mapeia 'Wizard' -> 'mago'. Homebrew desconhecida vira o nome minusculo (nao se perde)."""
    name = (name or "").strip()
    return CLASS_MAP.get(name, name.lower())


def _base_name(token):
    """'Wizard (PHB'24)' -> 'Wizard' (corta a 1a edicao em diante)."""
    return token.split("(", 1)[0].strip()


def _parse_subclass(token):
    """'Arcane Trickster (PHB'24) Rogue' -> ('Arcane Trickster', 'ladino').
    O nome da subclasse e o que vem antes do 1o '('; a classe-pai e o que vem depois do ULTIMO ')'."""
    sub = token.split("(", 1)[0].strip()
    parent_raw = token.rsplit(")", 1)[-1].strip() if ")" in token else ""
    return sub, class_key(parent_raw)


def _level(raw):
    """'Cantrip' -> 0; '1st'..'9th' -> 1..9."""
    raw = (raw or "").strip()
    if raw in LEVEL_WORDS:
        return LEVEL_WORDS[raw]
    m = re.match(r"(\d+)", raw)
    return int(m.group(1)) if m else None


def _split(cell):
    return [t.strip() for t in (cell or "").split(",") if t.strip()]


def parse():
    """Le o Spells.csv e devolve a lista de magias normalizadas (ordenada por nivel, nome)."""
    spells = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            base = set()
            for col in ("Classes", "Optional/Variant Classes"):
                for tok in _split(r.get(col)):
                    key = class_key(_base_name(tok))
                    if key in USER_CLASSES:       # descarta classe-base homebrew (Tamer)
                        base.add(key)
            subs = {}
            for tok in _split(r.get("Subclasses")):
                sub, parent = _parse_subclass(tok)
                if parent in USER_CLASSES:        # descarta subclasse de pai homebrew (Monster Hunter)
                    subs[(parent, sub)] = True    # dedup (une PHB'14/'24)
            school_raw = (r.get("School") or "").strip()
            ritual = "(ritual)" in school_raw
            spells.append({
                "name": (r.get("Name") or "").strip(),
                "level": _level(r.get("Level")),
                "school": school_raw.replace("(ritual)", "").strip(),
                "ritual": ritual,
                "classes": sorted(base),
                "subclasses": [{"sub": s, "parent": p} for (p, s) in sorted(subs)],
            })
    spells.sort(key=lambda s: (s["level"] if s["level"] is not None else 99, s["name"].lower()))
    return spells


def main():
    spells = parse()
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(spells, f, ensure_ascii=False, indent=1)

    by_level = Counter(s["level"] for s in spells)
    by_school = Counter(s["school"] for s in spells)
    by_class = Counter(c for s in spells for c in s["classes"])
    by_parent = Counter(sc["parent"] for s in spells for sc in s["subclasses"])
    print(f"Magias: {len(spells)}  ->  {OUT_PATH}")
    print("Por nivel:", dict(sorted(by_level.items(), key=lambda x: (x[0] is None, x[0]))))
    print("Escolas:", dict(by_school.most_common()))
    print("Classes-base (de quem e na lista principal):")
    for c, n in by_class.most_common():
        print(f"  {n:4}  {c}")
    print("Subclasses por classe-pai (top 12):")
    for c, n in by_parent.most_common(12):
        print(f"  {n:4}  {c}")


if __name__ == "__main__":
    main()
