"""Regras de negócio: estado do motor a partir da leitura.

Reproduz o contrato do `analytics/rules_engine.py` da Sprint 3 (mesmos limites e estados):
saudavel | atencao | critico | manutencao (motor parado).
"""
from dataclasses import dataclass

from . import config


@dataclass(frozen=True)
class Violacao:
    grandeza: str
    nivel: str   # 'atencao' | 'critico'
    valor: float
    limite: float


def avaliar(leitura: dict) -> tuple[str, list[Violacao]]:
    """Retorna (estado, violações). Motor parado vira 'manutencao' e não gera violações."""
    if leitura.get("rotacao_rpm", 0) == 0 and leitura.get("corrente_a", 0) == 0:
        return "manutencao", []
    violacoes = []
    for grandeza, (atencao, critico) in config.LIMITES.items():
        v = leitura[grandeza]
        if v >= critico:
            violacoes.append(Violacao(grandeza, "critico", v, critico))
        elif v >= atencao:
            violacoes.append(Violacao(grandeza, "atencao", v, atencao))
    if any(v.nivel == "critico" for v in violacoes):
        return "critico", violacoes
    return ("atencao" if violacoes else "saudavel"), violacoes


def motivo(estado: str, violacoes: list[Violacao]) -> str:
    if estado == "manutencao":
        return "motor parado (rotação e corrente = 0)"
    if not violacoes:
        return "todas as grandezas dentro dos limites"
    return "; ".join(f"{v.grandeza}={v.valor:g} (>= {v.limite:g}, {v.nivel})" for v in violacoes)
