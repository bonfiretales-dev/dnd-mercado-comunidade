"""Seed de usuarios de teste (ambiente de desenvolvimento).

Cria 3 contas prontas para exercitar a cadeia coletar -> forjar -> encantar,
uma conta por profissao do slice vertical (Minerador, Ferreiro, Encantador).
Idempotente: pula quem ja existe, entao pode rodar quantas vezes quiser.

Rode (a partir da raiz do projeto), depois do seed de dominio:
    python -m seed.seed_users
ou automaticamente no final de:
    python -m seed
"""
from app import create_app
from app.extensions import db
from app.models import User, Character, Profession, Material, CharacterProfession
from app.services import inventory
from config import Config

# (login, senha, nome do personagem, profissao inicial)
TEST_USERS = [
    ("mineiro",    "senha123", "Thrain Mao-de-Pedra", "minerador"),
    ("ferreiro",   "senha123", "Durin Forjabarba",    "ferreiro"),
    ("encantador", "senha123", "Elara Tecela-Arcana", "encantador"),
]

# Personagem de debug: nivel alto (4 slots de profissao), as profissoes do slice +
# Coureiro, e um loadout valido p/ forjar JA (8 neutro + 6 especifico + 6 reagente
# = a "regra dos 20" de uma arma tier 1).
FROST = {
    "login": "frost", "password": "senha123", "char_name": "Frost",
    "level": 20, "professions": ["minerador", "ferreiro", "coureiro", "alfaiate", "joalheiro", "escultor", "inventor", "alquimista", "escriba", "encantador"],
    # Multiclasse de teste p/ o Escriba: Feiticeiro 13 (7o circ.) + Paladino 5 (2o) +
    # Ladino 2 ARCANO (meio-conjurador, 1o) = 20 niveis. Exibe cada classe separada.
    "classes": [
        {"class": "feiticeiro", "levels": 13},
        {"class": "paladino", "levels": 5},
        {"class": "ladino", "levels": 2, "arcane": True},
    ],
    "mark": "scribing",   # Marca de Escrita (Casa Sivis) - tematica p/ o Escriba
    # Atributos (1-10) + proficiencia (1-6) de teste (nv20 => prof 6). So as variaveis (debug).
    "attributes": {"forca": 5, "destreza": 6, "constituicao": 6,
                   "inteligencia": 8, "sabedoria": 7, "carisma": 5},
    "proficiencia": 6,
    # (role, tier, quantidade, material preferido)  -> 8/6/6 = 20 itens
    "loadout": [
        ("neutro",     1, 8, "Ferro"),
        ("especifico", 1, 6, None),
        ("reagente",   1, 6, None),
    ],
}


def _ensure_user(login, password, char_name, prof_key, gold):
    """Cria conta + personagem ativo + profissao inicial. Devolve o Character ou None se ja existia."""
    if User.query.filter_by(username=login).first():
        return None
    user = User(username=login, email=f"{login}@teste.local")
    user.set_password(password)
    db.session.add(user)
    db.session.flush()  # garante user.id

    # nivel 11 (rank Topazio: coleta T1-T2) + atributos/proficiencia modestos p/ a conta funcionar
    # com a trava nova (sem comum, T1 exige score 6): score = 6 + 3 = 9 -> craft/coleta T1-T2(-T3).
    char = Character(user_id=user.id, name=char_name, gold=gold, level=11)
    for _a in ("forca", "destreza", "constituicao", "inteligencia", "sabedoria", "carisma"):
        setattr(char, _a, 6)
    char.proficiencia = 3
    db.session.add(char)
    db.session.flush()  # garante char.id
    user.active_character_id = char.id

    prof = Profession.query.filter_by(key=prof_key).first()
    if prof:
        db.session.add(CharacterProfession(character_id=char.id, profession_id=prof.id))
    return char


def _stock_miner():
    """Da ao mineiro um estoque inicial p/ ja ver inventario (e futuramente vender no mercado)."""
    miner = User.query.filter_by(username="mineiro").first()
    if not miner or not miner.active_character_id:
        return
    mats = (Material.query.filter_by(source_profession="minerador")
            .order_by(Material.tier).limit(3).all())
    for m in mats:
        if inventory.get_quantity(miner.active_character_id, m.id) == 0:
            inventory.add_quantity(miner.active_character_id, m.id, 20)


def _pick_material(role, tier, prefer=None):
    """Acha um material por papel+tier; tenta o preferido, senao o 1o por nome."""
    if prefer:
        m = Material.query.filter_by(role=role, tier=tier, name=prefer).first()
        if m:
            return m
    return Material.query.filter_by(role=role, tier=tier).order_by(Material.name).first()


def _ensure_frost():
    """Cria a Frost (debug): nivel alto, 3 profissoes do slice. Idempotente."""
    if User.query.filter_by(username=FROST["login"]).first():
        return None
    user = User(username=FROST["login"], email=f"{FROST['login']}@teste.local")
    user.set_password(FROST["password"])
    db.session.add(user)
    db.session.flush()

    char = Character(user_id=user.id, name=FROST["char_name"],
                     gold=Config.STARTING_GOLD, level=FROST["level"])
    char.classes = FROST.get("classes", [])   # grava o multiclasse de teste (classes_json)
    char.mark = FROST.get("mark")              # Marca Draconica de teste
    for _k, _v in FROST.get("attributes", {}).items():   # atributos de teste
        setattr(char, _k, _v)
    char.proficiencia = FROST.get("proficiencia", 1)
    db.session.add(char)
    db.session.flush()
    user.active_character_id = char.id

    for key in FROST["professions"]:
        prof = Profession.query.filter_by(key=key).first()
        if prof:
            db.session.add(CharacterProfession(character_id=char.id, profession_id=prof.id))
    return char


def _stock_frost():
    """Da a Frost a 'regra dos 20' (8 neutro + 6 especifico + 6 reagente, tier 1)."""
    frost = User.query.filter_by(username=FROST["login"]).first()
    if not frost or not frost.active_character_id:
        return
    for role, tier, qty, prefer in FROST["loadout"]:
        mat = _pick_material(role, tier, prefer)
        if mat and inventory.get_quantity(frost.active_character_id, mat.id) == 0:
            inventory.add_quantity(frost.active_character_id, mat.id, qty)


def run(verbose=True):
    app = create_app()
    with app.app_context():
        created = 0
        for login, password, char_name, prof_key in TEST_USERS:
            if _ensure_user(login, password, char_name, prof_key, Config.STARTING_GOLD) is not None:
                created += 1
        frost_created = _ensure_frost() is not None
        db.session.commit()
        _stock_miner()
        _stock_frost()
        db.session.commit()

        if verbose:
            existed = len(TEST_USERS) - created
            print(f"Usuarios de teste: {created} criado(s), {existed} ja existia(m).")
            print(f"Gold inicial por personagem: {Config.STARTING_GOLD}")
            print("-" * 52)
            for login, password, char_name, prof_key in TEST_USERS:
                print(f"  login: {login:<11} senha: {password:<10} -> {char_name} ({prof_key})")
            profs = "+".join(FROST["professions"])
            tag = "criada" if frost_created else "ja existia"
            print(f"  login: {FROST['login']:<11} senha: {FROST['password']:<10} "
                  f"-> {FROST['char_name']} (debug nv{FROST['level']}: {profs}) [{tag}]")
            print("-" * 52)
    return created + (1 if frost_created else 0)


if __name__ == "__main__":
    run()
