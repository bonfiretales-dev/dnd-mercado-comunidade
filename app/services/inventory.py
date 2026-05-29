"""Operacoes atomicas de inventario (mochila de materiais do personagem).

Centralizado porque coleta, forja e mercado precisam todos do mesmo
"adicionar/remover N de um material" sem reimplementar o upsert.
"""
from app.extensions import db
from app.models import CharacterInventory


def get_quantity(character_id, material_id):
    inv = CharacterInventory.query.filter_by(
        character_id=character_id, material_id=material_id).first()
    return inv.quantity if inv else 0


def has_quantity(character_id, material_id, qty):
    return get_quantity(character_id, material_id) >= qty


def add_quantity(character_id, material_id, qty):
    """Soma qty ao material (cria a linha se nao existir). Devolve a nova quantidade."""
    inv = CharacterInventory.query.filter_by(
        character_id=character_id, material_id=material_id).first()
    if inv is None:
        inv = CharacterInventory(
            character_id=character_id, material_id=material_id, quantity=0)
        db.session.add(inv)
    inv.quantity += qty
    return inv.quantity


def remove_quantity(character_id, material_id, qty):
    """Remove qty do material. Devolve True se havia saldo; False (sem alterar) se faltou."""
    inv = CharacterInventory.query.filter_by(
        character_id=character_id, material_id=material_id).first()
    if inv is None or inv.quantity < qty:
        return False
    inv.quantity -= qty
    if inv.quantity == 0:
        db.session.delete(inv)
    return True
