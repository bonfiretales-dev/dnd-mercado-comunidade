import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-troque-em-producao")
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "game.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Timer do ciclo de criacao (coletar / forjar / encantar).
    # True  -> 60s por etapa (modo debug)
    # False -> 7 dias reais por etapa
    DEBUG_TIMER = True
    STAGE_SECONDS_DEBUG = 60
    STAGE_SECONDS_PROD = 7 * 24 * 60 * 60

    # Gold inicial de cada novo personagem (para participar do mercado desde o inicio).
    STARTING_GOLD = 5000

    @classmethod
    def stage_seconds(cls):
        return cls.STAGE_SECONDS_DEBUG if cls.DEBUG_TIMER else cls.STAGE_SECONDS_PROD
