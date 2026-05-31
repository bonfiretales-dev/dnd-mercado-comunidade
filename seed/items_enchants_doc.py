"""Gera o documento de REFERENCIA: todo tipo de item + encantamentos e custos.

Le a fonte de verdade (BaseTemplate no banco + enchant_rules + enchant_data) e escreve
`itens_e_encantamentos.md`. Para cada tipo de item diz a FAMILIA de encanto (Arma, Foco,
Armadura, Escudo, Vestimenta/Joia, Municao, Consumivel), o rotulo do bonus do slot 1, a
profissao que faz, o slot do corpo e se e encantavel. Depois lista CADA encantamento (bonus,
dados, resistencia, evasao, imunidade a critico, magias por circulo) com o CUSTO em PONTOS.

Rode:  python -m seed.items_enchants_doc
"""
import os
from collections import defaultdict

from app import create_app
from app.models import BaseTemplate
from app.services import enchant_rules as R
from app.services import enchant_data as D

METAL_ARMOR = ("armadura", "elmo", "manoplas")   # custo de CA = VEST (6/20/24)
CONSUM = ("bomba", "granada", "pocao", "pergaminho")  # nao encantavel (uso unico)
TIERS = [1, 2, 3, 4, 5]


def family(kind):
    if kind == "arma":
        return "Arma"
    if kind in R.FOCUS_KINDS:
        return "Foco"
    if kind == "escudo":
        return "Escudo"
    if kind in METAL_ARMOR:
        return "Armadura (metal)"
    if kind in R.AMMO_KINDS:
        return "Municao"
    if kind in CONSUM:
        return "Consumivel"
    return "Vestimenta/Joia"


def slot1_label(kind):
    if kind == "arma" or kind in R.AMMO_KINDS:
        return "+N acerto e dano (fisico)"
    if kind in R.FOCUS_KINDS:
        return "+N ataque magico e CD"
    if kind in CONSUM:
        return "(nao encanta)"
    return "+N CA (defesa)"


def enchantable(kind):
    if kind in CONSUM:
        return "Nao (consumivel)"
    if kind in R.AMMO_KINDS:
        return "Sim — em lote (so bonus)"
    return "Sim (3 slots)"


def bonus_cost_table(kind):
    return tuple(R.bonus_points(b, kind) for b in (1, 2, 3))


def build(app_ctx_templates):
    """Recebe a lista de BaseTemplate (ja dentro de app_context) e devolve o markdown."""
    by_kind = defaultdict(list)
    for b in app_ctx_templates:
        by_kind[b.kind].append(b)

    # ordem de exibicao das familias
    fam_order = ["Arma", "Foco", "Escudo", "Armadura (metal)", "Vestimenta/Joia",
                 "Municao", "Consumivel"]
    kinds_by_fam = defaultdict(list)
    for kind in by_kind:
        kinds_by_fam[family(kind)].append(kind)

    L = []
    L.append("# Itens & Encantamentos — referencia completa")
    L.append("")
    L.append("_Gerado de `seed/items_enchants_doc.py` (fonte: BaseTemplate + `enchant_rules` + "
             "`enchant_data`)._ O **tipo de encanto** de um item e o seu `base_type`; ele cai em "
             "uma destas **familias**, que decidem o que o Slot 1 faz e quanto custa.")
    L.append("")

    # ---------- 1. Familias ----------
    L.append("## 1. Familias de encanto")
    L.append("")
    L.append("| Familia | Slot 1 (bonus) | Custo bonus +1/+2/+3 | Slot 2 | Slot 3 | Encantavel? |")
    L.append("|---|---|---|---|---|---|")
    fam_row = {
        "Arma":             ("+N acerto e dano fisico", "3 / 10 / 20", "Dados elementais (+Nd6)", "Magia do elemento", "Sim (3 slots)"),
        "Foco":             ("+N ataque magico e CD",   "3 / 10 / 20", "Dados elementais (+Nd6)", "Magia do elemento", "Sim (3 slots)"),
        "Escudo":           ("+N CA",                   "3 / 10 / 20", "Resistencia a elemento", "Magia + Imunidade a Critico", "Sim (3 slots)"),
        "Armadura (metal)": ("+N CA",                   "6 / 20 / 24", "Resistencia / Evasao de Magia", "Magia + Imunidade a Critico", "Sim (3 slots)"),
        "Vestimenta/Joia":  ("+N CA",                   "3 / 10 / 20", "Resistencia a elemento", "Magia do elemento", "Sim (3 slots)"),
        "Municao":          ("+N (lote, so bonus)",     "3 / 10 / 20", "—", "—", "Sim — lote"),
        "Consumivel":       ("(nao encanta)",           "—",          "—", "—", "Nao"),
    }
    for fam in fam_order:
        r = fam_row[fam]
        L.append(f"| **{fam}** | {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |")
    L.append("")
    L.append("> **Nota de design:** o custo de CA **6/20/24** so vale para `armadura`, `elmo` e "
             "`manoplas` (metal do Ferreiro). O **escudo** paga **3/10/20** de proposito (CA de escudo "
             "e barata — esta explicito no codigo). Ja as **vestimentas/joias de pano** (anel, cinto, "
             "capa, tabardo, asas...) tambem pagam **3/10/20**, mas isso e um *efeito colateral* de "
             "`WEARABLE_KINDS` so listar as 3 pecas de metal. Se quiser que elas custem como armadura, "
             "e so adiciona-las a `WEARABLE_KINDS`.")
    L.append("")

    # ---------- 2. Catalogo ----------
    L.append("## 2. Catalogo de tipos de item")
    L.append("")
    L.append("Cada `tipo` (= `base_type`) com a familia de encanto, o slot do corpo, a profissao "
             "que faz e o que o Slot 1 dá.")
    L.append("")
    for fam in fam_order:
        kinds = sorted(kinds_by_fam.get(fam, []))
        if not kinds:
            continue
        L.append(f"### {fam}")
        L.append("")
        L.append("| Tipo | Itens | Slot 1 | Slot corpo | Profissao(oes) | Encantavel |")
        L.append("|---|---|---|---|---|---|")
        for kind in kinds:
            items = by_kind[kind]
            names = ", ".join(sorted((i.name_clean or i.name) for i in items))
            if len(names) > 90:
                names = f"{len(items)} bases (ex.: " + ", ".join(
                    sorted((i.name_clean or i.name) for i in items)[:4]) + "...)"
            slots = ", ".join(sorted({(i.slot or "—") for i in items}))
            profs = ", ".join(sorted({(i.craft_key or "—") for i in items}))
            L.append(f"| `{kind}` | {names} | {slot1_label(kind)} | {slots} | {profs} | {enchantable(kind)} |")
        L.append("")

    # ---------- 3. Custos dos encantamentos (pontos) ----------
    L.append("## 3. Encantamentos e custo (em PONTOS)")
    L.append("")
    L.append("Cada item tem **3 slots**; cada slot e UMA escolha. A soma dos pontos nao pode passar "
             "o **teto do tier** (secao 5). Os custos:")
    L.append("")
    L.append("### 3.1 Slot 1 — bonus")
    L.append("")
    L.append("| Familia | +1 | +2 | +3 |")
    L.append("|---|---|---|---|")
    L.append(f"| Arma / Foco / Escudo / Vestimenta / Municao | {R.PT_BONUS_ARMA[1]} | {R.PT_BONUS_ARMA[2]} | {R.PT_BONUS_ARMA[3]} |")
    L.append(f"| Armadura (metal: armadura/elmo/manoplas) | {R.PT_BONUS_VEST[1]} | {R.PT_BONUS_VEST[2]} | {R.PT_BONUS_VEST[3]} |")
    L.append("")
    L.append("Alternativa de Slot 1 (so armadura/escudo): **Imunidade a Critico** = "
             f"**{D.DEFENSIVE_EFFECTS['crit']['pts']} pontos** (acertos criticos contra voce viram "
             "acertos normais; disponivel a partir do tier "
             f"{D.DEFENSIVE_EFFECTS['crit']['tier']}).")
    L.append("")
    L.append("### 3.2 Slot 2 — efeito elemental")
    L.append("")
    L.append("| Efeito | Custo | Onde | Observacao |")
    L.append("|---|---|---|---|")
    L.append(f"| Dado de dano elemental (cada +1d6) | {R.PT_DADO} pts/dado | Arma, Foco | o elemento tem de estar no item |")
    L.append(f"| Resistencia a elemento | {R.PT_RESIST} pts | Escudo, Armadura, Vestimenta (tier 2+) | metade do dano daquele elemento |")
    sp = D.SLOT2_SPECIAL["Energia"]
    L.append(f"| {sp['name']} | {R.PT_EVASION} pts | so **armadura** com **Energia** (tier {sp['tier']}+) | meia salvaguarda de For/Con vs magia |")
    L.append("")
    L.append("### 3.3 Slot 3 — magia (por circulo)")
    L.append("")
    L.append("O item canaliza uma magia real do elemento escolhido (so se o elemento der magia; "
             "Normal nao da). Custo pelo **circulo** (= nivel da magia):")
    L.append("")
    L.append("| Circulo | Truque (0) | 1o | 2o | 3o | 4o | 5o |")
    L.append("|---|---|---|---|---|---|---|")
    L.append("| Pontos | " + " | ".join(str(R.PT_SPELL[c]) for c in range(6)) + " |")
    L.append("")

    # ---------- 4. Limites por tier por familia ----------
    L.append("## 4. O que cada familia libera por tier")
    L.append("")
    fam_kind = {"Arma": "arma", "Foco": "cajado", "Escudo": "escudo",
                "Armadura (metal)": "armadura", "Vestimenta/Joia": "anel", "Municao": "municao"}
    for fam in ["Arma", "Foco", "Escudo", "Armadura (metal)", "Vestimenta/Joia", "Municao"]:
        kind = fam_kind[fam]
        L.append(f"### {fam}")
        L.append("")
        L.append("| Tier | Bonus max | Dados max | Resistencia | Magia ate | Defensivos |")
        L.append("|---|---|---|---|---|---|")
        for t in TIERS:
            a = R.allowed(kind, t)
            circ = "—" if a["max_circle"] < 0 else f"{a['max_circle']}o circulo"
            defs = ", ".join(D.DEFENSIVE_EFFECTS[k]["name"] for k in a["defensives"]) or "—"
            res = "sim" if a["resist"] else "—"
            dice = f"{a['max_dice']}d6" if a["max_dice"] else "—"
            bon = f"+{a['max_bonus']}" if a["max_bonus"] else "—"
            # evasao (so armadura/Energia)
            if fam == "Armadura (metal)" and t >= D.SLOT2_SPECIAL["Energia"]["tier"]:
                defs = (defs + ", Evasao de Magia (c/ Energia)") if defs != "—" else "Evasao de Magia (c/ Energia)"
            L.append(f"| T{t} | {bon} | {dice} | {res} | {circ} | {defs} |")
        L.append("")

    # ---------- 5. Teto de pontos por tier ----------
    L.append("## 5. Teto de pontos por tier")
    L.append("")
    L.append("A soma dos 3 slots nao pode passar o teto. **Atunamento** sobe o teto ~25% (a folga "
             "serve, p.ex., para encaixar uma magia de circulo alto):")
    L.append("")
    L.append("| Tier | Sem atunamento | Com atunamento |")
    L.append("|---|---|---|")
    for t in TIERS:
        no, yes = R.POINTS_CEILING[t]
        L.append(f"| T{t} ({R.RARITY_NAME[t]}) | {no} | {yes} |")
    L.append("")

    # ---------- 6. Magias por elemento (apendice) ----------
    L.append("## 6. Apendice — magias por elemento x circulo (Slot 3)")
    L.append("")
    L.append("A magia que o item canaliza vem do **elemento** dos materiais. Grade completa:")
    L.append("")
    L.append("| Elemento | Truque (2pt) | 1o (3pt) | 2o (6pt) | 3o (10pt) | 4o (14pt) | 5o (20pt) |")
    L.append("|---|---|---|---|---|---|---|")
    for el, circ in D.ELEMENT_SPELLS.items():
        row = [el] + [circ.get(c, "—") for c in range(6)]
        L.append("| " + " | ".join(row) + " |")
    L.append("")

    return "\n".join(L)


def write_doc(path=None):
    if path is None:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(base, "itens_e_encantamentos.md")
    app = create_app()
    with app.app_context():
        templates = BaseTemplate.query.order_by(BaseTemplate.kind, BaseTemplate.name).all()
        md = build(templates)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(md)
    return path


if __name__ == "__main__":
    p = write_doc()
    print("documento escrito:", p)
