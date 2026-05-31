"""Gate de tier + desconto de insumo por ATRIBUTO + PROFICIENCIA.

Vale p/ FORJA de artesao e ENCANTO (NAO p/ coleta). Regra do usuario:
  score = valor (do personagem) do atributo da profissao + proficiencia.
  - T1/T2/T3/T4/T5 exigem score >= 6 / 8 / 9 / 11 / 12 p/ liberar a receita (nenhum tier e gratis).
  - desconto no INSUMO (gold) cresce 10% por ponto ACIMA do threshold do tier, ate 30% (3 pontos).
    Ex.: score 9 -> 30% de desconto no insumo das receitas T1.
O Escriba usa o tier do COMPONENTE (scribe.CIRCLE_MAT_TIER[circulo]); o encanto usa o tier do item.
"""
from app.services import scribe   # CIRCLE_MAT_TIER (Escriba usa o tier do componente)

# Soma minima (atributo + proficiencia) p/ LIBERAR a receita de cada tier, da aba
# "Tabela de Calculo de Desconto" da planilha. NAO existe "comum"/tier gratis: o piso e
# T1 = incomum menor (exige 6). T1..T5 = incomum menor / maior / raro menor / maior / muito raro menor.
TIER_THRESHOLD = {1: 6, 2: 8, 3: 9, 4: 11, 5: 12}
MAX_DISCOUNT_STEPS = 3   # ate 3 pontos acima do threshold -> ate 30%


def _has_expertise(character, profession):
    """Se o personagem ligou Expertise nesta profissao (toggle no Config)."""
    if profession is None:
        return False
    from app.models import CharacterProfession   # import local p/ evitar ciclo na carga
    cp = CharacterProfession.query.filter_by(
        character_id=character.id, profession_id=profession.id).first()
    return bool(cp and cp.expertise)


def craft_score(character, profession):
    """MAIOR atributo da profissao (valor do personagem) + proficiencia.
    Expertise ligada DOBRA a proficiencia. Ex.: Ferreiro (Forca|Constituicao) pega o maior dos dois."""
    attrs = profession.attribute_list if profession else []
    best = max((character.attribute(a) for a in attrs), default=0)
    prof = (character.proficiencia or 1) * (2 if _has_expertise(character, profession) else 1)
    return best + prof


def effective_tier(kind, tier):
    """Tier (1-6) usado no gate/desconto. Pergaminho usa o tier do COMPONENTE (CIRCLE_MAT_TIER)."""
    if kind == "pergaminho":
        return scribe.CIRCLE_MAT_TIER.get(tier, 5)
    return max(1, min(int(tier or 1), 5))


def tier_unlocked(score, eff_tier):
    return score >= TIER_THRESHOLD.get(eff_tier, 0)


def discount(score, eff_tier):
    """Fracao de desconto no insumo (0.0 .. 0.30). 0 se o tier nem esta liberado."""
    if not tier_unlocked(score, eff_tier):
        return 0.0
    steps = min(max(0, score - TIER_THRESHOLD.get(eff_tier, 0)), MAX_DISCOUNT_STEPS)
    return steps * 0.10


def discount_pct(score, eff_tier):
    """Desconto em % inteiro (0..30), p/ exibir na UI."""
    return int(round(discount(score, eff_tier) * 100))


def discounted(base_insumo, score, eff_tier):
    """Insumo (gold) ja com o desconto aplicado, arredondado."""
    return int(round((base_insumo or 0) * (1 - discount(score, eff_tier))))


def unlocked_tiers(score):
    """Tiers 1-5 liberados pelo score (p/ a dropdown de forja)."""
    return [t for t in (1, 2, 3, 4, 5) if tier_unlocked(score, t)]
