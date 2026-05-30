"""Parser das armas-base de `armas bonfire.html` (catalogo D&D 5.5 2024).

O arquivo e um *view-source* duplamente codificado: o HTML real foi escapado
(`<td>` virou `&lt;td&gt;`) e embrulhado em marcacao do visualizador. Recuperamos
o HTML interno em dois passos:
    1. re.sub(r"<[^>]+>", "", ...)  -> remove as tags do visualizador
    2. html.unescape(...)          -> decodifica &lt;/&gt; de volta em tags reais

Depois disso o conteudo e uma tabela limpa por secao <h3>:
    Arma | Preco | Dano | Propriedades | Maestrias

Excluimos a secao "Armas de Fogo" (firearms) — um ferreiro nao forja polvora.
*Tocha (Acesa)* (1d4 Fogo) fica, pois e uma arma branca de dano-Fogo, nao firearm.
"""
import html
import re

WEAPONS_HTML = "armas bonfire.html"
SOURCE = "D&D 5.5 2024"

# Nomes-nucleo femininos que NAO terminam em "a" (a heuristica padrao erraria).
_FEMININE_EXCEPTIONS = {"foice"}


def _section_category(heading):
    """Mapeia o titulo <h3> para a categoria do BaseTemplate. None = ignorar."""
    h = heading.lower()
    if "fogo" in h:
        return None  # Armas de Fogo: firearms, excluidas
    dist = "dist" in h  # casa "Distancia" mesmo com acento mal-decodificado
    if "simples" in h:
        return "simples_dist" if dist else "simples_corpo"
    if "marciais" in h or "marcial" in h:
        return "marcial_dist" if dist else "marcial_corpo"
    return None


def _clean_name(raw):
    """Remove glosa em ingles entre parenteses: 'Bordao (Quarterstaff)' -> 'Bordao'."""
    return re.sub(r"\s*\(.*?\)\s*$", "", raw).strip()


def _infer_gender(name_clean):
    """Heuristica PT de genero pelo substantivo-nucleo (1a palavra).

    'Espada Longa' -> nucleo 'Espada' -> termina em 'a' -> feminino.
    'Martelo Leve' -> nucleo 'Martelo' -> masculino. Excecoes: Foice (f).
    """
    head = name_clean.split()[0].lower() if name_clean else ""
    if head in _FEMININE_EXCEPTIONS:
        return "f"
    return "f" if head.endswith("a") else "m"


def _split_damage(dano):
    """'1d8 Perf.' -> ('1d8', 'Perf'). Tolera celulas sem dado ('Nenhum')."""
    dano = dano.strip()
    m = re.match(r"(\d+d\d+)\s*(.*)$", dano)
    if not m:
        return dano, ""
    dice, dtype = m.group(1), m.group(2).strip().rstrip(".")
    return dice, dtype


def parse_weapons(path=WEAPONS_HTML):
    """Le `armas bonfire.html` e devolve a lista de armas forjaveis (sem firearms).

    Cada item: dict(kind, name, name_clean, gender, category, damage,
    damage_type, properties, masteries, price, source).
    """
    with open(path, encoding="utf-8") as f:
        content = f.read()
    inner = html.unescape(re.sub(r"<[^>]+>", "", content))

    # parts = [preambulo, titulo1, corpo1, titulo2, corpo2, ...]
    parts = re.split(r"<h3>([^<]+)</h3>", inner)
    weapons = []
    for k in range(1, len(parts), 2):
        heading = parts[k].strip()
        category = _section_category(heading)
        if category is None:
            continue
        body = parts[k + 1]
        for row in re.findall(r"<tr>(.*?)</tr>", body, re.S):
            cells = re.findall(r"<td>(.*?)</td>", row, re.S)
            if len(cells) != 5:
                continue  # pula cabecalho (<th>) e linhas malformadas
            name, price, dano, props, masteries = (c.strip() for c in cells)
            name_clean = _clean_name(name)
            dice, dtype = _split_damage(dano)
            weapons.append({
                "kind": "arma",
                "name": name,
                "name_clean": name_clean,
                "gender": _infer_gender(name_clean),
                "category": category,
                "damage": dice,
                "damage_type": dtype,
                "properties": props,
                "masteries": masteries,
                "price": price,
                "source": SOURCE,
            })
    return weapons


def parse_firearms(path=WEAPONS_HTML):
    """Le SO a secao 'Armas de Fogo' (firearms) — bases exclusivas do Inventor.

    Mesma estrutura de `parse_weapons`, mas com category='firearm' (o Ferreiro nao as faz).
    """
    with open(path, encoding="utf-8") as f:
        inner = html.unescape(re.sub(r"<[^>]+>", "", f.read()))
    parts = re.split(r"<h3>([^<]+)</h3>", inner)
    out = []
    for k in range(1, len(parts), 2):
        if "fogo" not in parts[k].strip().lower():
            continue
        for row in re.findall(r"<tr>(.*?)</tr>", parts[k + 1], re.S):
            cells = re.findall(r"<td>(.*?)</td>", row, re.S)
            if len(cells) != 5:
                continue
            name, price, dano, props, masteries = (c.strip() for c in cells)
            name_clean = _clean_name(name)
            dice, dtype = _split_damage(dano)
            out.append({
                "kind": "arma", "name": name, "name_clean": name_clean,
                "gender": _infer_gender(name_clean), "category": "firearm",
                "damage": dice, "damage_type": dtype, "properties": props,
                "masteries": masteries, "price": price, "source": SOURCE,
            })
    return out


def main():
    weapons = parse_weapons()
    by_cat = {}
    for w in weapons:
        by_cat.setdefault(w["category"], []).append(w)
    print(f"Total de armas forjaveis: {len(weapons)} (firearms excluidas)\n")
    for cat, items in by_cat.items():
        print(f"  {cat}: {len(items)}")
    print()
    for w in weapons:
        print(f"  [{w['gender']}] {w['name_clean']:<22} "
              f"{w['damage'] or '-':<5} {w['damage_type'] or '-':<5} "
              f"| {w['properties'][:40]}")


if __name__ == "__main__":
    main()
