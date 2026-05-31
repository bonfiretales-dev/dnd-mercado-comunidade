"""Operacoes atomicas de inventario (mochila de materiais do personagem).

Centralizado porque coleta, forja e mercado precisam todos do mesmo
"adicionar/remover N de um material" sem reimplementar o upsert.
"""
from app.extensions import db
from app.models import CharacterInventory, Item, Material, MarketListing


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


# --------------------------- INVENTARIO UNICO --------------------------- #
def list_inventory(character_id):
    """Monta o inventario unico do personagem em 4 categorias, para a UI.

    Os dois armazenamentos continuam por baixo — `CharacterInventory` guarda as
    materias-primas (uma linha por material, com quantidade) e `Item` guarda os
    bens individuais (forjados/encantados). A 'unificacao' e so de apresentacao:
    esta funcao le os dois e devolve 4 baldes.

      raw           -> materias-primas com saldo > 0 (linhas CharacterInventory)
      manufaturados -> Itens forjados ainda crus (status 'cru')
      encantados    -> Itens ja encantados (status 'encantado')
      consumiveis   -> Itens consumiveis (status 'consumivel': municao/pocao/bomba)

    Bens listados no mercado ficam em custodia (saem do inventario), entao nao
    aparecem aqui — evita vender/forjar duas vezes o mesmo bem.
    """
    raw = (CharacterInventory.query
           .join(Material, CharacterInventory.material_id == Material.id)
           .filter(CharacterInventory.character_id == character_id,
                   CharacterInventory.quantity > 0)
           .order_by(Material.tier, Material.name)
           .all())
    items = (Item.query
             .filter_by(owner_character_id=character_id)
             .order_by(Item.created_at.desc())
             .all())
    # itens com oferta ativa estao em custodia logica -> some do inventario
    listed_ids = {
        ref_id for (ref_id,) in db.session.query(MarketListing.ref_id)
        .filter_by(listing_type="item", status="ativo").all()
    }
    visible = [it for it in items if it.id not in listed_ids]
    return {
        "raw": raw,
        "manufaturados": [it for it in visible if it.status == "cru"],
        "encantados": [it for it in visible if it.status == "encantado"],
        "consumiveis": [it for it in visible if it.status == "consumivel"],
    }
