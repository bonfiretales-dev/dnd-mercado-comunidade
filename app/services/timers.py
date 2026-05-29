"""Maquina de estados dos jobs (coletar / forjar / encantar).

Regra do servidor: 1 job ativo por personagem. `ends_at` e gravado no inicio;
a conclusao e verificada on-read e pelo endpoint /api/jobs/check (polling do JS).
DEBUG_TIMER define 60s vs 7 dias por etapa.
"""
import json
from datetime import timedelta

from config import Config
from app.extensions import db
from app.models import Job, Material, utcnow
from app.services import inventory


class JobError(Exception):
    """Erro de validacao de job, com mensagem amigavel em PT p/ flash."""


def active_job(character_id):
    return Job.query.filter_by(character_id=character_id, status="ativo").first()


def _ensure_idle(character_id):
    if active_job(character_id):
        raise JobError("Voce ja tem um trabalho em andamento. Espere ele terminar.")


def collection_yield(material):
    """Quantos itens uma coleta rende. Comuns rendem mais; raros, menos."""
    by_rarity = {"comum": 20, "incomum": 12, "raro": 6, "muito raro": 3}
    return by_rarity.get((material.rarity or "").lower(), 10)


def start_collection(character, material, profession):
    """Inicia um job de coleta de `material`. Levanta JobError se invalido."""
    _ensure_idle(character.id)
    qty = collection_yield(material)
    seconds = Config.stage_seconds()
    now = utcnow()
    job = Job(
        character_id=character.id, profession_id=profession.id, job_type="coletar",
        inputs_json=json.dumps({"material_id": material.id, "quantity": qty}),
        label=f"Coletando {qty}x {material.name}",
        started_at=now, ends_at=now + timedelta(seconds=seconds),
        status="ativo", debug=Config.DEBUG_TIMER,
    )
    db.session.add(job)
    db.session.commit()
    return job


def _complete_collection(job):
    data = json.loads(job.inputs_json or "{}")
    material_id, qty = data.get("material_id"), data.get("quantity", 0)
    inventory.add_quantity(job.character_id, material_id, qty)
    mat = db.session.get(Material, material_id)
    job.status = "concluido"
    job.output_ref = material_id
    return f"Coleta concluida: +{qty}x {mat.name if mat else 'material'} no inventario."


_DISPATCH = {
    "coletar": _complete_collection,
    # "forjar":  _complete_forge,     # Fase F
    # "encantar": _complete_enchant,  # Fase G
}


def complete_job(job):
    """Executa o efeito de conclusao do job conforme seu tipo. Devolve mensagem."""
    handler = _DISPATCH.get(job.job_type)
    if handler is None:
        raise JobError(f"Tipo de job desconhecido: {job.job_type}")
    msg = handler(job)
    db.session.commit()
    return msg


def check_and_complete(character_id):
    """Se houver job ativo e pronto, conclui. Devolve dict para a UI/JSON."""
    job = active_job(character_id)
    if job is None:
        return {"completed": False, "active": False, "message": "Nenhum trabalho ativo."}
    if not job.is_ready:
        return {"completed": False, "active": True, "seconds_left": job.seconds_left(),
                "message": job.label or "Trabalho em andamento."}
    message = complete_job(job)
    return {"completed": True, "active": False, "message": message}
