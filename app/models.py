import json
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
    # Multiclasse (base do Escriba): JSON [{"class","levels","arcane"}]. Ate 20 niveis somados.
    classes_json = db.Column(db.Text, default="[]")
    # Marca Draconica do EFA (talento): chave de UMA marca (ex.: "scribing") ou None.
    mark = db.Column(db.String(40))
    # Talento Potente Dragonmark: se True, TODA a lista da marca entra na transcricao
    # (qualquer circulo); se False, so ate o maior circulo das classes.
    has_potent = db.Column(db.Boolean, default=False, nullable=False)
    # Atributos (1-10) + proficiencia (1-6). Hardcodados no MVP (settaveis no debug do Config).
    # Base p/ a mecanica FUTURA de craft escalado: o "tier de craft" sera f(atributo-da-profissao,
    # proficiencia); ao forjar item de tier menor, "soma a diferenca" e produz mais copias de uma vez.
    # Por enquanto so as variaveis (nada as consome ainda).
    forca = db.Column(db.Integer, default=1, nullable=False)
    destreza = db.Column(db.Integer, default=1, nullable=False)
    constituicao = db.Column(db.Integer, default=1, nullable=False)
    inteligencia = db.Column(db.Integer, default=1, nullable=False)
    sabedoria = db.Column(db.Integer, default=1, nullable=False)
    carisma = db.Column(db.Integer, default=1, nullable=False)
    proficiencia = db.Column(db.Integer, default=1, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)

    @property
    def classes(self):
        """Lista de classes do personagem (parse do classes_json). [] se vazio/invalido."""
        try:
            data = json.loads(self.classes_json or "[]")
            return data if isinstance(data, list) else []
        except (ValueError, TypeError):
            return []

    @classes.setter
    def classes(self, value):
        self.classes_json = json.dumps(value or [])

    @property
    def attributes(self):
        """Dict dos 6 atributos do personagem (nome da coluna -> valor)."""
        return {a: getattr(self, a) for a in
                ("forca", "destreza", "constituicao", "inteligencia", "sabedoria", "carisma")}

    def attribute(self, name):
        """Valor do atributo pelo nome (como em Profession.attribute, ex.: 'Inteligencia').
        Normaliza acentos/caixa; 0 se desconhecido. Gancho p/ a mecanica futura olhar o atributo
        da profissao que esta forjando."""
        key = (name or "").strip().lower()
        for a, b in (("ç", "c"), ("ã", "a"), ("á", "a"), ("é", "e"), ("ê", "e"),
                     ("í", "i"), ("ó", "o"), ("ô", "o")):
            key = key.replace(a, b)
        return getattr(self, key) if key in self.attributes else 0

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
    attribute = db.Column(db.String(60))   # 2+ atributos por virgula: "Forca,Constituicao" (score = o maior)
    description = db.Column(db.Text)

    @property
    def attribute_list(self):
        """Atributos da profissao (split por virgula). O score de craft usa o MAIOR deles."""
        return [a.strip() for a in (self.attribute or "").split(",") if a.strip()]


class CharacterProfession(db.Model):
    __tablename__ = "character_profession"
    id = db.Column(db.Integer, primary_key=True)
    character_id = db.Column(db.Integer, db.ForeignKey("characters.id"), nullable=False)
    profession_id = db.Column(db.Integer, db.ForeignKey("professions.id"), nullable=False)
    attribute_bonus = db.Column(db.Integer, default=0)   # (legado, nao usado)
    tool_expertise = db.Column(db.Integer, default=0)    # (legado, nao usado)
    # Expertise: se True, DOBRA a proficiencia no score de craft DESTA profissao (toggle no Config).
    expertise = db.Column(db.Boolean, default=False, nullable=False)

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
    output_quantity = db.Column(db.Integer, default=1)            # quantos itens por forja (consumiveis: municao=20)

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


class BaseTemplate(db.Model):
    """Catalogo de bases forjaveis (camada de *flavor* do D&D 5.5 2024).

    Separa o 'o que e o item' (dano/CA/tags, especifico de cada arma) do 'o que
    custa forjar' (materiais/tier, generico — fica no Recipe). Um Item forjado
    aponta para o BaseTemplate e herda dele as Propriedades/Maestrias e o dano/CA.
    """
    __tablename__ = "base_templates"
    id = db.Column(db.Integer, primary_key=True)
    kind = db.Column(db.String(20), nullable=False)              # arma|armadura|escudo
    name = db.Column(db.String(120), nullable=False, index=True) # nome de catalogo (com glosa)
    name_clean = db.Column(db.String(120))                       # nome-nucleo p/ o naming adjetival
    gender = db.Column(db.String(1), default="m")                # f|m (concordancia do adjetivo)
    # arma: simples_corpo|simples_dist|marcial_corpo|marcial_dist
    # armadura: leve|media|pesada ; escudo: escudo
    category = db.Column(db.String(30))
    # slot de corpo onde o item e equipado na ficha (externa) — so classificacao/filtro,
    # NAO ha mecanica de equipar aqui. Provisorio p/ arma/armadura/escudo; reconciliar
    # com a aba Slot de "Encantamento e Slot.xlsx" quando entrarem os vestiveis (Fase K+).
    slot = db.Column(db.String(30))                              # Empunhadura|Peitoral|Cabeca|Pescoco|...
    # profissao de artesao que forja esta base (ferreiro|coureiro|alfaiate|joalheiro|...).
    # profession() lista as bases por craft_key; cada base pertence a uma cadeia de craft.
    craft_key = db.Column(db.String(40))
    damage = db.Column(db.String(20))                            # "1d8" (so armas)
    damage_type = db.Column(db.String(20))                       # Cort|Perf|Conc|Fogo (so armas)
    armor_class = db.Column(db.String(20))                       # "11 + Des" / "16" (armaduras/escudo)
    properties = db.Column(db.Text)                              # tags CSV (Propriedades)
    masteries = db.Column(db.Text)                               # Maestrias (so armas)
    str_req = db.Column(db.Integer, default=0)                   # Forca minima (armaduras pesadas)
    stealth_disadv = db.Column(db.Boolean, default=False)        # desvantagem em Furtividade
    price = db.Column(db.String(40))                             # preco de referencia ("15 PO")
    source = db.Column(db.String(60))


class Item(db.Model):
    __tablename__ = "items"
    id = db.Column(db.Integer, primary_key=True)
    owner_character_id = db.Column(db.Integer, db.ForeignKey("characters.id"), nullable=False)
    name_generated = db.Column(db.String(200), nullable=False)
    base_template_id = db.Column(db.Integer, db.ForeignKey("base_templates.id"))  # base de catalogo (dano/CA/tags)
    base_type = db.Column(db.String(60))
    tier = db.Column(db.Integer)
    rarity = db.Column(db.String(40))
    family = db.Column(db.String(40))
    # os 3 materiais usados na forja (o "feito de") — gravados p/ exibir sempre os 3
    neutral_material_id = db.Column(db.Integer, db.ForeignKey("materials.id"))
    specific_material_id = db.Column(db.Integer, db.ForeignKey("materials.id"))
    reagent_material_id = db.Column(db.Integer, db.ForeignKey("materials.id"))
    element_id = db.Column(db.Integer, db.ForeignKey("elements.id"))
    enchantment_id = db.Column(db.Integer, db.ForeignKey("enchantments.id"))
    enchant_level = db.Column(db.Integer, default=0)
    enchant_json = db.Column(db.Text)   # build dos 3 slots do encantamento (bonus/dano-resist/efeito + flavor)
    gold_value = db.Column(db.Integer, default=0)
    quantity = db.Column(db.Integer, default=1)                  # lote (consumiveis: municao=20); demais=1
    status = db.Column(db.String(20), default="cru")             # cru|encantado|consumivel
    crafted_by = db.Column(db.Integer, db.ForeignKey("characters.id"))
    created_at = db.Column(db.DateTime, default=utcnow)

    element = db.relationship("Element")
    enchantment = db.relationship("Enchantment")
    owner = db.relationship("Character", foreign_keys=[owner_character_id])
    base_template = db.relationship("BaseTemplate")
    neutral_material = db.relationship("Material", foreign_keys=[neutral_material_id])
    specific_material = db.relationship("Material", foreign_keys=[specific_material_id])
    reagent_material = db.relationship("Material", foreign_keys=[reagent_material_id])

    def made_of(self):
        """Os 3 materiais usados na forja (o 'feito de'), p/ exibir no inventario.

        Lista SEMPRE todos os materiais gravados — nao esconde os 'sem graca' (era
        esse o bug: o Ferro Negro, sem elemento/efeito, sumia da exibicao). Cada
        material vem com papel, elemento (se != Normal), afinidade (familia) e
        efeito pratico (se houver).
        """
        kind = self.base_template.kind if self.base_template else None
        roles = (("neutro", self.neutral_material),
                 ("especifico", self.specific_material),
                 ("reagente", self.reagent_material))
        out = []
        for label, mat in roles:
            if mat is None:
                continue
            eff = (mat.weapon_effect if kind == "arma" else mat.armor_effect) or ""
            elem = mat.element.name if mat.element and (mat.element.name or "").lower() != "normal" else None
            aff = (mat.affinity_raw or "").strip()
            out.append({
                "name": mat.name,
                "role": label,
                "element": elem,
                "affinity": aff if aff and aff != "-" else None,
                "effect": eff if len(eff) > 1 and eff.upper() not in ("N/A", "NA") else None,
            })
        return out

    def consumable_damage(self):
        """Dano de area de bomba/granada: (2+tier)d6 — 3d6 no tier 1, +1d6 por tier.

        O TIPO de dano e o `element` que o jogador escolheu na forja (entre os elementos dos
        3 materiais), gravado em `element_id`; Fogo por padrao quando nada foi escolhido /
        todos eram Normal. None p/ itens sem dano de area (ex.: municao, insumo da arma de fogo).
        """
        if self.base_type not in ("bomba", "granada"):
            return None
        tier = self.tier or 1
        dice = 2 + tier   # tier 1 -> 3d6; +1d6 por tier acima
        el = self.element.name if self.element else None
        dtype = el if (el and el.lower() != "normal") else "Fogo"
        return f"{dice}d6 de {dtype}"

    def consumable_save_dc(self):
        """Texto da CD do teste de resistencia de uma granada (jogada por um personagem):
        8 + proficiencia + Inteligencia ou Destreza de quem a joga. As bombas de barril sao
        catapultadas (arma de cerco), entao nao usam a CD pessoal de quem arremessa."""
        if self.base_type != "granada":
            return None
        return "CD = 8 + proficiencia + Inteligencia ou Destreza de quem a joga"

    def enchant_summary(self):
        """Linhas legiveis dos 3 slots do encantamento + flavor, p/ o inventario.

        Le `enchant_json` (gravado em _complete_enchant). Devolve dict {lines, attunement,
        points, flavor} ou None se o item nao for encantado.
        """
        import json as _json
        if not self.enchant_json:
            return None
        try:
            d = _json.loads(self.enchant_json)
        except (ValueError, TypeError):
            return None
        from app.services import enchant_data, enchant_rules
        lines = []
        if d.get("bonus"):
            if self.base_type in ("arma", "municao", "flecha"):
                blabel = "acerto e dano"
            elif self.base_type in enchant_rules.FOCUS_KINDS:
                blabel = "ataque magico e CD"
            else:
                blabel = "CA"
            lines.append(f"+{d['bonus']} de {blabel}")
        if d.get("slayer"):
            n = d.get("slayer_dice") or 1
            lines.append(f"Matadora de {d['slayer']}: +{n}d6 do dano da arma "
                         f"so ao acertar {d['slayer']}")
        dkey = d.get("defensive")
        if dkey:
            df = enchant_data.defensive_for(dkey)
            if df:
                lines.append(df["name"])
        if d.get("dice"):
            lines.append(f"+{d['dice']}d6 de {d.get('dice_element', '')}")
        if d.get("resist"):
            lines.append(f"Resistencia a {d.get('resist_element', '')}")
        if d.get("evasion"):
            lines.append("Evasao de Magia")
        circle = d.get("spell_circle")
        if circle is not None and d.get("spell_element"):
            sp = enchant_data.enchant_spell(d["spell_element"], int(circle))   # nome REAL (magia por tematica)
            if sp:
                lines.append(f"{sp} ({d['spell_element']}, "
                             f"{enchant_data.CIRCLE_LABEL.get(int(circle), '?')})")
        return {"lines": lines, "attunement": d.get("attunement"),
                "points": d.get("points", 0), "flavor": d.get("flavor", ""),
                "elements": d.get("elements", [])}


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


class BuyOrder(db.Model):
    """Pedido de compra ('procura-se'): um comprador quer um item que o mercado ainda nao tem.
    Sem escrow; cumprido por AUTO-MATCH quando alguem anuncia um item compativel (o mais antigo casa)."""
    __tablename__ = "buy_orders"
    id = db.Column(db.Integer, primary_key=True)
    buyer_character_id = db.Column(db.Integer, db.ForeignKey("characters.id"), nullable=False)
    order_kind = db.Column(db.String(20), nullable=False)          # manufaturado|encantado
    base_template_id = db.Column(db.Integer, db.ForeignKey("base_templates.id"))  # tipo do item (nullable)
    tier = db.Column(db.Integer)                                   # tier desejado (nullable)
    # manufaturado: {"elements": [...]} (subconjunto, qualquer ordem)
    # encantado:    {"bonus": N|null, "slot2": {...}|null, "slot3": {...}|null}
    criteria_json = db.Column(db.Text)
    status = db.Column(db.String(20), default="aberto")            # aberto|cumprido|cancelado
    created_at = db.Column(db.DateTime, default=utcnow, index=True)

    buyer = db.relationship("Character", foreign_keys=[buyer_character_id])
    base_template = db.relationship("BaseTemplate")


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
