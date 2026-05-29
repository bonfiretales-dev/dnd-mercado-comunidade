"""Mercado: vitrine de ofertas + compra manual e Quick-Buy (FIFO)."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Character, BaseTemplate, Element, Profession
from app.services import market_service

bp = Blueprint("market", __name__)


def _active_character():
    if not current_user.active_character_id:
        return None
    return db.session.get(Character, current_user.active_character_id)


@bp.route("/comprar")
@login_required
def index():
    char = _active_character()
    if char is None:
        flash("Crie e selecione um personagem ativo primeiro.", "warning")
        return redirect(url_for("settings.index"))
    # nao mostra as proprias ofertas (nao da p/ comprar de si mesmo)
    offers = market_service.browse(exclude_character_id=char.id)
    mine = market_service.my_listings(char.id)
    bases = (BaseTemplate.query
             .order_by(BaseTemplate.kind, BaseTemplate.category, BaseTemplate.name).all())
    elements = [e.name for e in Element.query.order_by(Element.name).all()]
    # slots de corpo distintos (p/ o filtro da aba Buscar) — so classificacao
    slots = [s for (s,) in (db.session.query(BaseTemplate.slot)
             .filter(BaseTemplate.slot.isnot(None)).distinct()
             .order_by(BaseTemplate.slot).all()) if s]
    # profissoes de craft (artesao) p/ o planner de materiais
    craft_profs = (Profession.query.filter_by(category="artesao")
                   .order_by(Profession.name).all())
    return render_template(
        "market/comprar.html", char=char, offers=offers, mine=mine,
        bases=bases, elements=elements, slots=slots, tiers=[1, 2, 3, 4, 5, 6],
        craft_profs=craft_profs)


@bp.route("/comprar/oferta", methods=["POST"])
@login_required
def buy():
    """Compra manual de uma oferta especifica escolhida na lista."""
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    listing_id = request.form.get("listing_id", type=int)
    try:
        listing, total = market_service.buy_listing(char, listing_id)
    except market_service.MarketError as e:
        flash(str(e), "warning")
        return redirect(url_for("market.index"))
    name = market_service.good_name(listing.listing_type, listing.ref_id)
    flash(f"Compra concluida: '{name}' por {total} gold.", "success")
    return redirect(url_for("market.index"))


@bp.route("/comprar/quickbuy", methods=["POST"])
@login_required
def quickbuy():
    """Quick-Buy: compra a melhor oferta (FIFO) do bem indicado."""
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    listing_type = request.form.get("listing_type")
    ref_id = request.form.get("ref_id", type=int)
    try:
        listing, total = market_service.quick_buy(char, listing_type, ref_id)
    except market_service.MarketError as e:
        flash(str(e), "warning")
        return redirect(url_for("market.index"))
    name = market_service.good_name(listing.listing_type, listing.ref_id)
    flash(f"Quick-Buy: '{name}' por {total} gold.", "success")
    return redirect(url_for("market.index"))


@bp.route("/comprar/cancelar", methods=["POST"])
@login_required
def cancelar():
    """Cancela uma oferta propria (aba Minhas Vendas) e devolve o bem da custodia."""
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    listing_id = request.form.get("listing_id", type=int)
    try:
        market_service.cancel_listing(char, listing_id)
    except market_service.MarketError as e:
        flash(str(e), "warning")
        return redirect(url_for("market.index"))
    flash("Oferta cancelada e o bem voltou para o seu inventario.", "success")
    return redirect(url_for("market.index"))


@bp.route("/comprar/materiais", methods=["POST"])
@login_required
def comprar_materiais():
    """Planner: compra automaticamente os materiais p/ forjar uma base+tier."""
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))
    profession_id = request.form.get("profession_id", type=int)
    base_id = request.form.get("base_template_id", type=int)
    tier = request.form.get("tier", type=int)
    base = db.session.get(BaseTemplate, base_id) if base_id else None
    if base is None or not tier or not profession_id:
        flash("Escolha a profissao, a base e o tier.", "error")
        return redirect(url_for("market.index"))
    elements = {
        "neutro": request.form.get("elem_neutro") or "",
        "especifico": request.form.get("elem_especifico") or "",
        "reagente": request.form.get("elem_reagente") or "",
    }
    try:
        res = market_service.plan_buy_materials(char, profession_id, base.kind, tier, elements)
    except market_service.MarketError as e:
        flash(str(e), "warning")
        return redirect(url_for("market.index"))

    b = res["bought"]
    flash(f"Comprei o minimo p/ forjar {base.name} (T{tier}): neutro {b['neutro']}, "
          f"especifico {b['especifico']}, reagente {b['reagente']} — gastei {res['spent']} gold.",
          "success")
    return redirect(url_for("market.index"))
