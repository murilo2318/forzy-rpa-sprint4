"""Suporte operacional: cruza a anomalia com a base técnica e registra a recomendação.

A base (`data/base_conhecimento.json`) usa os procedimentos e prazos do `nlp_summary`
da Sprint 3, por estado (atencao/critico) e por grandeza.
"""
import json
import sqlite3
from pathlib import Path

from . import config, logs
from .regras import Violacao
from .resiliencia import com_retry

_falhas_simuladas = 0  # usado só para demonstrar retry/fallback (--simular-falha)

FALLBACK = {
    "procedimento": "Base técnica indisponível: encaminhar o motor para inspeção por um técnico de manutenção.",
    "prazo": "o quanto antes",
}


def simular_falhas(n: int) -> None:
    global _falhas_simuladas
    _falhas_simuladas = n


@com_retry("suporte.base_tecnica")
def carregar_base(caminho: Path = config.BASE_CONHECIMENTO) -> dict:
    global _falhas_simuladas
    if _falhas_simuladas > 0:
        _falhas_simuladas -= 1
        raise ConnectionError("base técnica indisponível (falha simulada)")
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def ativo(base: dict, motor_id: str) -> dict:
    return base.get("ativos", {}).get(motor_id, {})


def recomendar(con: sqlite3.Connection, evento_id: int, ts: str, violacoes: list[Violacao]) -> int:
    """Registra uma recomendação por violação ainda não recomendada neste evento.

    Se a base técnica falhar após as tentativas, usa o procedimento genérico (fallback)
    e o fluxo segue: o evento nunca fica sem encaminhamento.
    """
    try:
        base = carregar_base()
        fonte = base.get("fonte", "base técnica")
    except Exception as exc:  # noqa: BLE001
        logs.registrar("ERROR", "suporte", "base técnica indisponível, usando procedimento genérico",
                       evento_id=evento_id, erro=str(exc))
        base, fonte = {"procedimentos": {}, "prazo": {}}, "fallback (base técnica indisponível)"
    novas = 0
    for v in violacoes:
        proc = base.get("procedimentos", {}).get(v.nivel, {}).get(v.grandeza) or FALLBACK["procedimento"]
        prazo = base.get("prazo", {}).get(v.nivel) or FALLBACK["prazo"]
        cur = con.execute(
            "INSERT OR IGNORE INTO recomendacoes"
            " (evento_id, ts, grandeza, nivel, valor, procedimento, prazo, fonte) VALUES (?,?,?,?,?,?,?,?)",
            (evento_id, ts, v.grandeza, v.nivel, v.valor, proc, prazo, fonte),
        )
        novas += cur.rowcount
    return novas
