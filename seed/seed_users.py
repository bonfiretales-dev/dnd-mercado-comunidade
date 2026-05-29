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


def _ensure_user(login, password, char_name, prof_key, gold):
    """Cria conta + personagem ativo + profissao inicial. Devolve o Character ou None se ja existia."""
    if User.query.filter_by(username=login).first():
        return None
    user = User(username=login, email=f"{login}@teste.local")
    user.set_password(password)
    db.session.add(user)
    db.session.flush()  # garante user.id

    char = Character(user_id=user.id, name=char_name, gold=gold)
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


def run(verbose=True):
    app = create_app()
    with app.app_context():
        created = 0
        for login, password, char_name, prof_key in TEST_USERS:
            if _ensure_user(login, password, char_name, prof_key, Config.STARTING_GOLD) is not None:
                created += 1
        db.session.commit()
        _stock_miner()
        db.session.commit()

        if verbose:
            existed = len(TEST_USERS) - created
            print(f"Usuarios de teste: {created} criado(s), {existed} ja existia(m).")
            print(f"Gold inicial por personagem: {Config.STARTING_GOLD}")
            print("-" * 52)
            for login, password, char_name, prof_key in TEST_USERS:
                print(f"  login: {login:<11} senha: {password:<10} -> {char_name} ({prof_key})")
            print("-" * 52)
    return created


if __name__ == "__main__":
    run()
