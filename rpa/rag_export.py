"""Exporta contexto operacional estruturado (JSONL) para o assistente/RAG consumir."""
import json
import sqlite3
from pathlib import Path

from . import config, suporte
from .regras import avaliar
from .resiliencia import com_retry


def montar_documentos(con: sqlite3.Connection) -> list[dict]:
    """Um documento por evento, com leituras recentes, recomendações e trilha."""
    docs = []
    for ev in con.execute("SELECT * FROM eventos ORDER BY id"):
        recs = [dict(r) for r in con.execute(
            "SELECT grandeza, nivel, valor, procedimento, prazo, fonte FROM recomendacoes"
            " WHERE evento_id=? ORDER BY id", (ev["id"],))]
        trilha = [dict(r) for r in con.execute(
            "SELECT ts, de_estado, para_estado, ator, detalhe FROM eventos_trilha"
            " WHERE evento_id=? ORDER BY id", (ev["id"],))]
        leituras = [dict(r) for r in con.execute(
            "SELECT ts, temp_c, vibracao_mms, corrente_a, tensao_v, rotacao_rpm FROM leituras"
            " WHERE motor_id=? AND ts>=? AND ts<=COALESCE(?, '9999') ORDER BY ts",
            (ev["motor_id"], ev["aberto_em"], ev["fechado_em"]))]
        texto = (f"Evento {ev['id']} do motor {ev['motor_id']}: severidade máxima {ev['severidade_max']}, "
                 f"estado {ev['estado']}. " + " ".join(
                     f"{r['grandeza']} em nível {r['nivel']} ({r['valor']:g}): {r['procedimento']}" for r in recs))
        docs.append({
            "id": f"evento-{ev['id']}", "motor_id": ev["motor_id"], "estado": ev["estado"],
            "severidade_max": ev["severidade_max"], "aberto_em": ev["aberto_em"],
            "fechado_em": ev["fechado_em"], "resolucao": ev["resolucao"],
            "texto": texto, "recomendacoes": recs, "trilha": trilha, "leituras": leituras,
        })
    return docs


@com_retry("rag_export")
def exportar(con: sqlite3.Connection, saida: Path = config.RAG_SAIDA) -> int:
    docs = montar_documentos(con)
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    tmp = saida.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for d in docs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    tmp.replace(saida)  # troca atômica: o RAG nunca lê um arquivo pela metade
    return len(docs)


def montar_status(con: sqlite3.Connection) -> list[dict]:
    """Estado atual de cada motor no formato do objeto Alert do alert_provider (Sprint 3)."""
    try:
        base = json.loads(Path(config.BASE_CONHECIMENTO).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - o snapshot não depende da base técnica
        base = {}
    saida = []
    for m in con.execute("SELECT * FROM motores ORDER BY id"):
        ev = con.execute(
            "SELECT * FROM eventos WHERE motor_id=? AND estado IN ('ABERTO','EM_TRATAMENTO','ENCAMINHADO')"
            " ORDER BY id DESC LIMIT 1", (m["id"],)).fetchone()
        rec = con.execute(
            "SELECT procedimento, prazo FROM recomendacoes WHERE evento_id=? ORDER BY id DESC LIMIT 1",
            (ev["id"],)).fetchone() if ev else None
        ult = con.execute("SELECT * FROM leituras WHERE motor_id=? ORDER BY ts DESC LIMIT 1", (m["id"],)).fetchone()
        desvios = []
        if ult:
            _, viol = avaliar(dict(ult))
            desvios = [{"campo": v.grandeza, "valor": v.valor, "nivel": v.nivel, "limite": v.limite} for v in viol]
        a = suporte.ativo(base, m["id"])
        saida.append({
            "equipamento_id": m["id"], "modelo": a.get("modelo", "—"), "local": a.get("local", "—"),
            "estado": m["status"], "severidade": config.GRAVIDADE[m["status"]],
            "recomendacao": rec["procedimento"] if rec else None, "prazo": rec["prazo"] if rec else None,
            "desvios": desvios, "timestamp": m["atualizado_em"],
            "evento_id": ev["id"] if ev else None, "evento_estado": ev["estado"] if ev else None,
            "aguardando_atuacao_humana": bool(ev and ev["estado"] == "ENCAMINHADO"),
        })
    return saida


@com_retry("status_export")
def exportar_status(con: sqlite3.Connection, saida: Path = config.STATUS_SAIDA) -> int:
    dados = montar_status(con)
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    tmp = saida.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(saida)
    return len(dados)
