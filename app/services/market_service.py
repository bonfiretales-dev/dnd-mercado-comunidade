"""Mercado entre jogadores com precos setados pelo sistema.

Modelo do slice:
  - Preco unico por bem, definido pelo sistema (sem leilao). Material vale
    `buy_price` (cai p/ sell_price/floor); Item vale `gold_value` (= sale_value
    da receita, ja gravado na forja). Comprador paga, vendedor recebe o total.
  - Anunciar poe o bem em CUSTODIA:
      * material -> sai do CharacterInventory para a `quantity` da oferta
        (impede vender e forjar o mesmo material);
      * item     -> dono continua o vendedor, mas a oferta ativa o esconde do
        inventario (owner_character_id e NOT NULL, nao da p/ esvaziar).
  - Comprar (manual `buy_listing` ou `quick_buy` FIFO) liquida a oferta:
    transfere gold, entrega o bem e registra uma Transaction.
"""
import json
from app.extensions import db
from app.models import (Character, Item, Material, MarketListing, Transaction, Recipe, Element,
                        BuyOrder, BaseTemplate)
from app.services import inventory


class MarketError(Exception):
    """Erro de validacao de mercado, com mensagem amigavel em PT p/ flash."""


# ------------------------------- PRECOS ------------------------------- #
def system_price(listing_type, ref_id):
    """Preco unitario que o sistema atribui a um bem (>= 1 p/ evitar oferta gratis)."""
    if listing_type == "material":
        mat = db.session.get(Material, ref_id)
        if mat is None:
            return 0
        return mat.buy_price or mat.sell_price or 1
    item = db.session.get(Item, ref_id)
    if item is None:
        return 0
    return item.gold_value or 1


def good_name(listing_type, ref_id):
    """Nome legivel do bem de uma oferta (p/ telas e historico)."""
    if listing_type == "material":
        mat = db.session.get(Material, ref_id)
        return mat.name if mat else "material"
    item = db.session.get(Item, ref_id)
    return item.name_generated if item else "item"


def good_attrs(listing_type, ref_id):
    """(tier, element_name) do bem de uma oferta — p/ os filtros da vitrine."""
    obj = db.session.get(Material if listing_type == "material" else Item, ref_id)
    if obj is None:
        return None, "Normal"
    return obj.tier, (obj.element.name if obj.element else "Normal")


def item_elements(item):
    """Array de elementos (distintos, nao-Normal) dos 3 materiais do item — p/ filtro/pedido."""
    out = []
    for mat in (item.neutral_material, item.specific_material, item.reagent_material):
        en = mat.element.name if (mat and mat.element) else None
        if en and en.lower() != "normal" and en not in out:
            out.append(en)
    return out


def item_enchant_slots(item):
    """{bonus, slot2:{tipo,element}|None, slot3:{element,circle}|None} do encanto, p/ casar/filtrar."""
    if not item or not item.enchant_json:
        return {}
    try:
        d = json.loads(item.enchant_json)
    except (ValueError, TypeError):
        return {}
    slot2 = None
    if d.get("dice"):
        slot2 = {"tipo": "dado", "element": d.get("dice_element")}
    elif d.get("resist"):
        slot2 = {"tipo": "resist", "element": d.get("resist_element")}
    elif d.get("evasion"):
        slot2 = {"tipo": "evasao", "element": "Energia"}
    slot3 = None
    if d.get("spell_circle") is not None and d.get("spell_element"):
        slot3 = {"element": d.get("spell_element"), "circle": int(d.get("spell_circle"))}
    return {"bonus": int(d.get("bonus") or 0), "defensive": d.get("defensive"),
            "slot2": slot2, "slot3": slot3}


def _active_item_listing(item_id):
    return MarketListing.query.filter_by(
        listing_type="item", ref_id=item_id, status="ativo").first()


# ------------------------------- ANUNCIAR ------------------------------- #
def list_for_sale(character, listing_type, ref_id, quantity=1):
    """Poe um bem do personagem a venda ao preco do sistema. Levanta MarketError."""
    if listing_type == "material":
        quantity = int(quantity or 0)
        if quantity <= 0:
            raise MarketError("Quantidade invalida.")
        # custodia: tira do inventario AGORA (so anuncia o que existe de fato)
        if not inventory.remove_quantity(character.id, ref_id, quantity):
            raise MarketError("Voce nao tem essa quantidade desse material.")
        unit_price = system_price("material", ref_id)
    elif listing_type == "item":
        item = db.session.get(Item, ref_id)
        if item is None or item.owner_character_id != character.id:
            raise MarketError("Esse item nao e seu.")
        if _active_item_listing(ref_id):
            raise MarketError("Esse item ja esta a venda.")
        quantity = 1
        unit_price = system_price("item", ref_id)
    else:
        raise MarketError("Tipo de oferta invalido.")

    listing = MarketListing(
        seller_character_id=character.id, listing_type=listing_type,
        ref_id=ref_id, quantity=quantity, unit_price=unit_price, status="ativo",
    )
    db.session.add(listing)
    db.session.commit()
    return listing


def cancel_listing(character, listing_id):
    """Cancela uma oferta do proprio personagem e devolve o bem da custodia."""
    listing = db.session.get(MarketListing, listing_id)
    if listing is None or listing.seller_character_id != character.id:
        raise MarketError("Oferta nao encontrada.")
    if listing.status != "ativo":
        raise MarketError("Essa oferta ja foi encerrada.")
    if listing.listing_type == "material":
        inventory.add_quantity(character.id, listing.ref_id, listing.quantity)
    listing.status = "cancelado"
    db.session.commit()
    return listing


# ------------------------------- COMPRAR ------------------------------- #
def _ensure_can_buy(buyer, listing):
    """Validacoes comuns a buy_listing e quick_buy. Levanta MarketError."""
    if listing is None or listing.status != "ativo":
        raise MarketError("Esta oferta nao esta mais disponivel.")
    if listing.seller_character_id == buyer.id:
        raise MarketError("Voce nao pode comprar a sua propria oferta.")
    total = listing.unit_price * listing.quantity
    if buyer.gold < total:
        raise MarketError(
            f"Gold insuficiente: a compra custa {total}, voce tem {buyer.gold}.")


def _settle(buyer, listing):
    """Liquida uma oferta ja validada: gold, entrega do bem e Transaction.

    Coracao compartilhado de buy_listing e quick_buy. So muda QUAL oferta chega
    aqui — a escolha (FIFO etc.) e o ponto de contribuicao mais abaixo.
    """
    total = listing.unit_price * listing.quantity
    seller = db.session.get(Character, listing.seller_character_id)
    buyer.gold -= total
    if seller:
        seller.gold += total

    if listing.listing_type == "material":
        inventory.add_quantity(buyer.id, listing.ref_id, listing.quantity)
    else:  # item: transfere a posse (saiu da custodia logica do vendedor)
        item = db.session.get(Item, listing.ref_id)
        if item:
            item.owner_character_id = buyer.id

    listing.status = "vendido"
    db.session.add(Transaction(
        buyer_id=buyer.id, seller_id=listing.seller_character_id,
        listing_type=listing.listing_type, ref_id=listing.ref_id,
        quantity=listing.quantity, price=total, kind="compra",
        description=f"{good_name(listing.listing_type, listing.ref_id)} x{listing.quantity}",
    ))
    db.session.commit()
    return total


def buy_listing(buyer, listing_id):
    """Compra manual de uma oferta especifica (o jogador escolheu na lista)."""
    listing = db.session.get(MarketListing, listing_id)
    _ensure_can_buy(buyer, listing)
    total = _settle(buyer, listing)
    return listing, total


# ================================================================== #
#  >>> PONTO DE CONTRIBUICAO DO USUARIO  (modo learning) <<<         #
#  Quando ha VARIAS ofertas do mesmo bem, qual o quick-buy compra?   #
#  Default abaixo = FIFO (a mais antiga). Trade-offs p/ explorar:    #
#    - menor preco primeiro (melhor p/ o comprador): order_by(       #
#      unit_price) — mas com preco setado pelo sistema as ofertas    #
#      tem o MESMO preco, entao FIFO e o desempate natural;          #
#    - desempate por preco quando os horarios empatam;               #
#    - corrida entre 2 compradores: _ensure_can_buy reconfere o      #
#      status 'ativo' antes de liquidar, mas ha uma janela TOCTOU    #
#      curta (aceitavel no dev local single-thread).                 #
#  Devolva uma MarketListing 'ativo' (ou None se nao houver).        #
# ================================================================== #
def _pick_quick_buy_listing(listing_type, ref_id):
    """Escolhe a oferta vencedora do quick-buy para (listing_type, ref_id)."""
    return (MarketListing.query
            .filter_by(listing_type=listing_type, ref_id=ref_id, status="ativo")
            .order_by(MarketListing.listed_at.asc())
            .first())
# ================================================================== #
#  <<< FIM DO PONTO DE CONTRIBUICAO >>>                              #
# ================================================================== #


def quick_buy(buyer, listing_type, ref_id):
    """Compra automatica do bem: pega a oferta vencedora (FIFO) e a liquida."""
    listing = _pick_quick_buy_listing(listing_type, ref_id)
    _ensure_can_buy(buyer, listing)
    total = _settle(buyer, listing)
    return listing, total


# ------------------------------- VITRINE ------------------------------- #
def _decorate(lst):
    """Oferta -> dict p/ a tela. Para itens, distingue Manufaturado (mostra 'feito de') de
    Encantado (mostra so os encantamentos + atunamento), e monta um campo `search` (nome +
    materiais/encantamentos) p/ a busca."""
    tier, element = good_attrs(lst.listing_type, lst.ref_id)
    d = {
        "listing": lst,
        "name": good_name(lst.listing_type, lst.ref_id),
        "unit_price": lst.unit_price,
        "total": lst.unit_price * lst.quantity,
        "seller": lst.seller.name if lst.seller else "?",
        "tier": tier or "",
        "element": element,
        "type_label": "material",
        "slot": "",                 # slot de corpo (so itens); material fica vazio
        "made_of": [],
        "enchant": None,
        "elements": [],             # array de elementos (manufaturado) p/ filtro/pedido
        "enchant_slots": {},        # {bonus, slot2, slot3} (encantado) p/ filtro/pedido
    }
    if lst.listing_type == "item":
        item = db.session.get(Item, lst.ref_id)
        if item is not None:
            d["slot"] = (item.base_template.slot or "") if item.base_template else ""
            if item.status == "encantado":
                d["type_label"] = "Encantado"
                d["enchant"] = item.enchant_summary()
                d["enchant_slots"] = item_enchant_slots(item)
            else:
                d["type_label"] = "Manufaturado"
                d["made_of"] = item.made_of()
                d["elements"] = item_elements(item)
    # texto pesquisavel: nome + tipo + materiais (manufaturado) ou encantos (encantado)
    parts = [d["name"], d["type_label"]]
    parts += [m["name"] for m in d["made_of"]]
    if d["enchant"]:
        parts += d["enchant"].get("elements", []) + d["enchant"].get("lines", [])
    d["search"] = " ".join(parts).lower()
    return d


def browse(exclude_character_id=None):
    """Ofertas ativas de OUTROS (vitrine /comprar -> aba Buscar)."""
    q = MarketListing.query.filter_by(status="ativo")
    if exclude_character_id is not None:
        q = q.filter(MarketListing.seller_character_id != exclude_character_id)
    rows = q.order_by(MarketListing.listed_at.asc()).all()
    return [_decorate(lst) for lst in rows]


def my_listings(character_id):
    """Ofertas ativas do proprio personagem (aba Minhas Vendas)."""
    rows = (MarketListing.query
            .filter_by(seller_character_id=character_id, status="ativo")
            .order_by(MarketListing.listed_at.desc()).all())
    return [_decorate(lst) for lst in rows]


_KIND_TO_BASE_TYPE = {"arma": "Arma", "armadura": "Armadura", "escudo": "Escudo"}


def _buy_partial(buyer, listing, qty):
    """Compra PARCIAL de qty unidades de uma oferta de material (reduz a oferta; se zerar,
    marca vendido). NAO faz commit — quem chama (plan_buy_materials) commita uma vez."""
    qty = min(qty, listing.quantity)
    total = listing.unit_price * qty
    seller = db.session.get(Character, listing.seller_character_id)
    buyer.gold -= total
    if seller:
        seller.gold += total
    inventory.add_quantity(buyer.id, listing.ref_id, qty)
    listing.quantity -= qty
    if listing.quantity <= 0:
        listing.status = "vendido"
    db.session.add(Transaction(
        buyer_id=buyer.id, seller_id=listing.seller_character_id,
        listing_type="material", ref_id=listing.ref_id, quantity=qty, price=total,
        kind="compra", description=f"{good_name('material', listing.ref_id)} x{qty}"))
    return total


def plan_buy_materials(buyer, profession_id, base_kind, tier, elements=None):
    """Compra o MINIMO de materiais p/ craftar uma base+tier DA PROFISSAO escolhida, via FIFO.

    `elements` (opcional) = {papel: nome_do_elemento} — restringe CADA papel a comprar so
    daquele elemento (ex.: {'reagente': 'Fogo'}); papel sem elemento = qualquer.

    Tudo-ou-nada: monta o plano (ofertas mais ANTIGAS primeiro, comprando so o que falta de
    cada uma) e so executa se TODO papel for coberto e o gold bastar. Caso contrario levanta
    MarketError sem comprar nada. Devolve {needs, bought, spent}.
    """
    elements = elements or {}
    base_type = _KIND_TO_BASE_TYPE.get(base_kind)
    recipe = (Recipe.query.filter_by(profession_id=profession_id, base_type=base_type,
                                     tier=tier, family="Neutra").first()
              or Recipe.query.filter_by(profession_id=profession_id, base_type=base_type,
                                        tier=tier).first())
    if recipe is None:
        raise MarketError("Essa profissao nao tem receita para esse item/tier "
                          "(por enquanto so o Ferreiro crafta a partir de materiais).")
    needs = {"neutro": recipe.neutral_qty or 0,
             "especifico": recipe.specific_qty or 0,
             "reagente": recipe.reagent_qty or 0}

    # FASE 1 (dry-run FIFO): planeja as compras parciais; aborta se faltar material.
    plan, total_cost = [], 0
    for role, need in needs.items():
        if need <= 0:
            continue
        want_el = (elements.get(role) or "").strip()
        q = (MarketListing.query
             .join(Material, MarketListing.ref_id == Material.id)
             .filter(MarketListing.listing_type == "material",
                     MarketListing.status == "ativo",
                     MarketListing.seller_character_id != buyer.id,
                     Material.role == role, Material.tier == tier))
        if want_el:
            el = Element.query.filter_by(name=want_el).first()
            q = q.filter(Material.element_id == (el.id if el else -1))
        offers = q.order_by(MarketListing.listed_at.asc()).all()   # FIFO
        remaining = need
        for off in offers:
            if remaining <= 0:
                break
            take = min(off.quantity, remaining)
            plan.append((off, take))
            total_cost += off.unit_price * take
            remaining -= take
        if remaining > 0:
            el_txt = f" de {want_el}" if want_el else ""
            raise MarketError(
                f"Nao temos materiais para isso no mercado: falta {remaining}x "
                f"'{role}'{el_txt} tier {tier}. Nenhuma compra foi feita.")

    if buyer.gold < total_cost:
        raise MarketError(
            f"Gold insuficiente: os materiais custam {total_cost}, voce tem {buyer.gold}.")

    # FASE 2: executa as compras parciais (FIFO) e commita de uma vez.
    bought = {"neutro": 0, "especifico": 0, "reagente": 0}
    spent = 0
    for off, take in plan:
        role = db.session.get(Material, off.ref_id).role
        spent += _buy_partial(buyer, off, take)
        bought[role] += take
    db.session.commit()
    return {"needs": needs, "bought": bought, "spent": spent}


# ============================ PEDIDOS DE COMPRA ============================ #
# "Procura-se": o comprador registra um pedido (SEM escrow). Quando alguem ANUNCIA um item
# compativel, o pedido aberto mais antigo casa e a venda acontece na hora (try_automatch).
def create_order(buyer, order_kind, base_template_id, tier, criteria):
    """Cria um pedido. `criteria`: manufaturado {"elements":[...]}; encantado
    {"bonus":N, "slot2":{...}, "slot3":{...}} (partes ausentes = qualquer)."""
    if order_kind not in ("manufaturado", "encantado"):
        raise MarketError("Tipo de pedido invalido.")
    criteria = criteria or {}
    if order_kind == "manufaturado" and not (base_template_id or criteria.get("elements")):
        raise MarketError("Diga ao menos o tipo do item ou um elemento.")
    if order_kind == "encantado" and not (criteria.get("bonus") or criteria.get("slot2") or criteria.get("slot3")):
        raise MarketError("Diga ao menos um efeito (bonus, slot 2 ou magia).")
    order = BuyOrder(buyer_character_id=buyer.id, order_kind=order_kind,
                     base_template_id=base_template_id or None, tier=tier or None,
                     criteria_json=json.dumps(criteria), status="aberto")
    db.session.add(order)
    db.session.commit()
    return order


def cancel_order(buyer, order_id):
    order = db.session.get(BuyOrder, order_id)
    if order is None or order.buyer_character_id != buyer.id:
        raise MarketError("Pedido nao encontrado.")
    if order.status != "aberto":
        raise MarketError("Esse pedido ja foi encerrado.")
    order.status = "cancelado"
    db.session.commit()
    return order


def order_matches(order, item):
    """O item anunciado satisfaz o pedido? (manufaturado: tipo+tier+elementos subconjunto;
    encantado: tipo+tier + bonus>= + slot2/slot3)."""
    if order is None or order.status != "aberto" or item is None:
        return False
    if order.base_template_id and item.base_template_id != order.base_template_id:
        return False
    if order.tier and item.tier != order.tier:
        return False
    try:
        crit = json.loads(order.criteria_json or "{}")
    except (ValueError, TypeError):
        crit = {}
    if order.order_kind == "manufaturado":
        return item.status == "cru" and set(crit.get("elements") or []).issubset(set(item_elements(item)))
    if item.status != "encantado":
        return False
    sl = item_enchant_slots(item)
    if crit.get("bonus") and sl.get("bonus", 0) < int(crit["bonus"]):
        return False
    c2 = crit.get("slot2")
    if c2:
        s2 = sl.get("slot2")
        if not s2 or s2.get("tipo") != c2.get("tipo"):
            return False
        if c2.get("element") and s2.get("element") != c2.get("element"):
            return False
    c3 = crit.get("slot3")
    if c3:
        s3 = sl.get("slot3")
        if not s3:
            return False
        if c3.get("element") and s3.get("element") != c3.get("element"):
            return False
        if c3.get("circle") and s3.get("circle", -1) < int(c3["circle"]):
            return False
    return True


def try_automatch(listing):
    """Anuncio de item -> cumpre o pedido aberto mais antigo compativel (outro char, com gold).
    Reusa `_settle`. Devolve {buyer, total, order_id} ou None."""
    if listing is None or listing.listing_type != "item" or listing.status != "ativo":
        return None
    item = db.session.get(Item, listing.ref_id)
    if item is None:
        return None
    for o in BuyOrder.query.filter_by(status="aberto").order_by(BuyOrder.created_at.asc()).all():
        if o.buyer_character_id == listing.seller_character_id or not order_matches(o, item):
            continue
        buyer = db.session.get(Character, o.buyer_character_id)
        if buyer is None or buyer.gold < listing.unit_price * listing.quantity:
            continue   # sem gold -> pula; pedido segue aberto, item vira oferta normal
        o.status = "cumprido"
        total = _settle(buyer, listing)   # gold/item/Transaction + commit (inclui o status do pedido)
        return {"buyer": buyer.name, "total": total, "order_id": o.id}
    return None


def _order_label(order):
    """Texto curto do criterio do pedido, p/ a tela."""
    base = order.base_template.name if order.base_template else "qualquer tipo"
    tier = f" T{order.tier}" if order.tier else ""
    try:
        crit = json.loads(order.criteria_json or "{}")
    except (ValueError, TypeError):
        crit = {}
    if order.order_kind == "manufaturado":
        els = ", ".join(crit.get("elements") or []) or "qualquer elemento"
        return f"{base}{tier} — {els}"
    parts = []
    if crit.get("bonus"):
        parts.append(f"+{crit['bonus']}+")
    if crit.get("slot2"):
        s2 = crit["slot2"]
        parts.append(s2.get("tipo", "?") + (f" {s2['element']}" if s2.get("element") else ""))
    if crit.get("slot3"):
        s3 = crit["slot3"]
        parts.append("magia" + (f" {s3['element']}" if s3.get("element") else "")
                     + (f" {s3['circle']}o+" if s3.get("circle") else ""))
    return f"{base}{tier} — " + (", ".join(parts) or "qualquer encanto")


def _decorate_order(order):
    return {"order": order, "kind": order.order_kind,
            "buyer": order.buyer.name if order.buyer else "?", "label": _order_label(order)}


def list_orders(exclude_character_id=None):
    """Pedidos abertos de OUTROS (quadro 'procura-se')."""
    q = BuyOrder.query.filter_by(status="aberto")
    if exclude_character_id is not None:
        q = q.filter(BuyOrder.buyer_character_id != exclude_character_id)
    return [_decorate_order(o) for o in q.order_by(BuyOrder.created_at.asc()).all()]


def my_orders(character_id):
    """Pedidos abertos do proprio personagem."""
    rows = (BuyOrder.query.filter_by(buyer_character_id=character_id, status="aberto")
            .order_by(BuyOrder.created_at.desc()).all())
    return [_decorate_order(o) for o in rows]
