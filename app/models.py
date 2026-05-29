from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db


def utcnow():
    """UTC ingenuo (naive) para comparacoes simples e sem DeprecationWarning."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    # id do personagem ativo (sem FK para evitar ciclo User<->Character no SQLite)
    active_character_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    characters = db.relationship("Character", backref="user", lazy=True)

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)


class Character(db.Model):
    __tablename__ = "characters"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(64), nullable=False)
    gold = db.Column(db.Integer, default=0, nullable=False)
    level = db.Column(db.Integer, default=1, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)

    inventory = db.relationship(
        "CharacterInventory", backref="character",
        lazy=True, cascade="all, delete-orphan",
    )
    professions = db.relationship(
        "CharacterProfession", backref="character",
        lazy=True, cascade="all, delete-orphan",
    )


class Profession(db.Model):
    __tablename__ = "professions"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(40), unique=True, nullable=False)        # minerador, ferreiro, encantador
    name = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(20), nullable=False)                # coleta|artesao|consumivel|encantamento
    attribute = db.Column(db.String(20))                               # Forca, Destreza, Inteligencia...
    description = db.Column(db.Text)


class CharacterProfession(db.Model):
    __tablename__ = "character_profession"
    id = db.Column(db.Integer, primary_key=True)
    character_id = db.Column(db.Integer, db.ForeignKey("characters.id"), nullable=False)
    profession_id = db.Column(db.Integer, db.ForeignKey("professions.id"), nullable=False)
    attribute_bonus = db.Column(db.Integer, default=0)   # bonus de atributo (entra na reducao de insumos)
    tool_expertise = db.Column(db.Integer, default=0)    # expertise na ferramenta (entra na reducao de insumos)

    profession = db.relationship("Profession")
    __table_args__ = (
        db.UniqueConstraint("character_id", "profession_id", name="uq_char_profession"),
    )


class Element(db.Model):
    __tablename__ = "elements"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40), unique=True, nullable=False)   # Eletrico, Fogo, Gelo...
    resistance_label = db.Column(db.String(80))                    # "Resistencia a Eletrico"


class Material(db.Model):
    __tablename__ = "materials"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, index=True)
    rarity = db.Column(db.String(40))
    tier = db.Column(db.Integer)                                   # 1..6
    role = db.Column(db.String(20))                                # neutro|especifico|reagente
    element_id = db.Column(db.Integer, db.ForeignKey("elements.id"))
    affinity_raw = db.Column(db.String(60))                        # afinidade original do documento
    source_profession = db.Column(db.String(40))                  # minerador, lenhador, herbalista...
    description = db.Column(db.Text)
    weapon_effect = db.Column(db.Text)
    armor_effect = db.Column(db.Text)
    locations = db.Column(db.Text)
    sell_price = db.Column(db.Integer, default=0)                  # quanto o sistema paga ao vender
    buy_price = db.Column(db.Integer, default=0)                   # quanto custa comprar do sistema

    element = db.relationship("Element")


class Recipe(db.Model):
    __tablename__ = "recipes"
    id = db.Column(db.Integer, primary_key=True)
    profession_id = db.Column(db.Integer, db.ForeignKey("professions.id"), nullable=False)
    base_type = db.Column(db.String(60), nullable=False)          # Arma, Armadura, Escudo
    base_category = db.Column(db.String(20))                      # arma|armadura|escudo
    family = db.Column(db.String(40))                            # Neutra|Lunar|Solar|Umbral|Cromatica|Onirica
    tier = db.Column(db.Integer, nullable=False)
    result_name = db.Column(db.String(120))                      # "Arma Basico de Ferro Lunar" (Base fabricada)
    element_id = db.Column(db.Integer, db.ForeignKey("elements.id"))  # elemento da base crua (p/ naming)
    # quais materiais a receita consome (8/6/6, 10/5/5 ou 9/6/5)
    neutral_material_id = db.Column(db.Integer, db.ForeignKey("materials.id"))
    specific_material_id = db.Column(db.Integer, db.ForeignKey("materials.id"))
    reagent_material_id = db.Column(db.Integer, db.ForeignKey("materials.id"))
    neutral_qty = db.Column(db.Integer, default=0)
    specific_qty = db.Column(db.Integer, default=0)
    reagent_qty = db.Column(db.Integer, default=0)
    materials_cost = db.Column(db.Integer)                        # custo de materiais (referencia)
    insumos_cost = db.Column(db.Integer)                          # custo de insumos (gold gasto p/ forjar)
    sale_value = db.Column(db.Integer)                            # valor de venda da base crua

    profession = db.relationship("Profession")
    element = db.relationship("Element")
    neutral_material = db.relationship("Material", foreign_keys=[neutral_material_id])
    specific_material = db.relationship("Material", foreign_keys=[specific_material_id])
    reagent_material = db.relationship("Material", foreign_keys=[reagent_material_id])


class Enchantment(db.Model):
    __tablename__ = "enchantments"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)              # LUZ, FOGO, GELO...
    element_id = db.Column(db.Integer, db.ForeignKey("elements.id"))
    max_level = db.Column(db.Integer, default=3)
    rarity_slot = db.Column(db.String(40))
    effect_desc = db.Column(db.Text)

    element = db.relationship("Element")


class CharacterInventory(db.Model):
    __tablename__ = "character_inventory"
    id = db.Column(db.Integer, primary_key=True)
    character_id = db.Column(db.Integer, db.ForeignKey("characters.id"), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey("materials.id"), nullable=False)
    quantity = db.Column(db.Integer, default=0, nullable=False)

    material = db.relationship("Material")
    __table_args__ = (
        db.UniqueConstraint("character_id", "material_id", name="uq_char_material"),
    )


class Item(db.Model):
    __tablename__ = "items"
    id = db.Column(db.Integer, primary_key=True)
    owner_character_id = db.Column(db.Integer, db.ForeignKey("characters.id"), nullable=False)
    name_generated = db.Column(db.String(200), nullable=False)
    base_type = db.Column(db.String(60))
    tier = db.Column(db.Integer)
    rarity = db.Column(db.String(40))
    family = db.Column(db.String(40))
    element_id = db.Column(db.Integer, db.ForeignKey("elements.id"))
    enchantment_id = db.Column(db.Integer, db.ForeignKey("enchantments.id"))
    enchant_level = db.Column(db.Integer, default=0)
    gold_value = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="cru")             # cru|encantado
    crafted_by = db.Column(db.Integer, db.ForeignKey("characters.id"))
    created_at = db.Column(db.DateTime, default=utcnow)

    element = db.relationship("Element")
    enchantment = db.relationship("Enchantment")
    owner = db.relationship("Character", foreign_keys=[owner_character_id])


class Job(db.Model):
    __tablename__ = "jobs"
    id = db.Column(db.Integer, primary_key=True)
    character_id = db.Column(db.Integer, db.ForeignKey("characters.id"), nullable=False)
    profession_id = db.Column(db.Integer, db.ForeignKey("professions.id"))
    job_type = db.Column(db.String(20), nullable=False)          # coletar|forjar|encantar
    recipe_id = db.Column(db.Integer, db.ForeignKey("recipes.id"))
    inputs_json = db.Column(db.Text)                             # JSON: materiais/refs consumidos
    output_ref = db.Column(db.Integer)                           # id do item/material resultante
    label = db.Column(db.String(200))                            # descricao curta p/ a UI
    started_at = db.Column(db.DateTime, default=utcnow)
    ends_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default="ativo")           # ativo|concluido|cancelado|coletado
    debug = db.Column(db.Boolean, default=True)

    character = db.relationship("Character", backref="jobs")
    profession = db.relationship("Profession")

    @property
    def is_ready(self):
        return self.status == "ativo" and utcnow() >= self.ends_at

    def seconds_left(self):
        return max(0, int((self.ends_at - utcnow()).total_seconds()))


class MarketListing(db.Model):
    __tablename__ = "market_listings"
    id = db.Column(db.Integer, primary_key=True)
    seller_character_id = db.Column(db.Integer, db.ForeignKey("characters.id"), nullable=False)
    listing_type = db.Column(db.String(20), nullable=False)      # material|item
    ref_id = db.Column(db.Integer, nullable=False)               # material_id ou item_id
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Integer, nullable=False)
    listed_at = db.Column(db.DateTime, default=utcnow, index=True)  # ordena o Quick-Buy (FIFO)
    status = db.Column(db.String(20), default="ativo")           # ativo|vendido|cancelado

    seller = db.relationship("Character", foreign_keys=[seller_character_id])


class Transaction(db.Model):
    __tablename__ = "transactions"
    id = db.Column(db.Integer, primary_key=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey("characters.id"))
    seller_id = db.Column(db.Integer, db.ForeignKey("characters.id"))
    listing_type = db.Column(db.String(20))
    ref_id = db.Column(db.Integer)
    quantity = db.Column(db.Integer)
    price = db.Column(db.Integer)                                # total da transacao
    kind = db.Column(db.String(30))                             # compra|venda|sistema
    description = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=utcnow)
