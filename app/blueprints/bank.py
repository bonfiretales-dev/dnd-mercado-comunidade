"""Banco: carteira (gold) + extrato das transacoes do personagem ativo."""
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import or_

from app.extensions import db
from app.models import Character, Transaction

bp = Blueprint("bank", __name__)


def _active_character():
    if not current_user.active_character_id:
        return None
    return db.session.get(Character, current_user.active_character_id)


@bp.route("/banco")
@login_required
def index():
    char = _active_character()
    if char is None:
        flash("Crie e selecione um personagem ativo primeiro.", "warning")
        return redirect(url_for("settings.index"))
    # extrato: transacoes em que o personagem foi comprador OU vendedor
    txs = (Transaction.query
           .filter(or_(Transaction.buyer_id == char.id,
                       Transaction.seller_id == char.id))
           .order_by(Transaction.created_at.desc())
           .limit(50).all())
    return render_template("bank.html", char=char, txs=txs)
