"""Inventario unico do personagem: 4 categorias + anunciar no mercado."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Character
from app.services import inventory as inventory_service, market_service

bp = Blueprint("inventory", __name__)


def _active_character():
    if not current_user.active_character_id:
        return None
    return db.session.get(Character, current_user.active_character_id)


@bp.route("/inventario")
@login_required
def index():
    char = _active_character()
    if char is None:
        flash("Crie e selecione um personagem ativo primeiro.", "warning")
        return redirect(url_for("settings.index"))
    buckets = inventory_service.list_inventory(char.id)
    return render_template("inventory.html", char=char, inv=buckets)


@bp.route("/inventario/vender", methods=["POST"])
@login_required
def vender():
    char = _active_character()
    if char is None:
        flash("Selecione um personagem ativo.", "warning")
        return redirect(url_for("settings.index"))

    listing_type = request.form.get("listing_type")
    ref_id = request.form.get("ref_id", type=int)
    quantity = request.form.get("quantity", type=int) or 1
    try:
        listing = market_service.list_for_sale(char, listing_type, ref_id, quantity)
    except market_service.MarketError as e:
        flash(str(e), "warning")
        return redirect(url_for("inventory.index"))

    name = market_service.good_name(listing.listing_type, listing.ref_id)
    match = market_service.try_automatch(listing)   # cumpre um pedido aberto compativel, se houver
    if match:
        flash(f"'{name}' cumpriu o pedido de {match['buyer']} e foi vendido na hora por "
              f"{match['total']} gold!", "success")
    else:
        flash(f"'{name}' anunciado no mercado por {listing.unit_price} gold cada.", "success")
    return redirect(url_for("inventory.index"))
