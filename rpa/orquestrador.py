"""Orquestrador: executa o fluxo completo, um ciclo por instante de leitura.

Fluxo de cada ciclo:
  captura -> validação/quarentena -> gravação -> regras -> status -> evento
  -> recomendação técnica -> exportação para o RAG -> encerramento/trilha
"""
import argparse
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

from . import config, db, encerramento, logs, rag_export, status, suporte
from .captura import FonteCSV, FonteHTTP, Lote
from .regras import avaliar


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def executar_ciclo(con: sqlite3.Connection, lote: Lote, origem: str,
                   rag_saida: Path = config.RAG_SAIDA, status_saida: Path = config.STATUS_SAIDA) -> dict:
    """Processa um lote. Falha em um motor ou etapa não derruba o ciclo."""
    r = {"lidas": len(lote.validas) + len(lote.rejeitadas), "gravadas": 0, "duplicadas": 0,
         "quarentena": len(lote.rejeitadas), "eventos_abertos": 0, "eventos_fechados": 0, "falhas": 0}
    cur = con.execute("INSERT INTO execucoes (ts_dados, iniciada_em) VALUES (?,?)", (lote.ts, _agora()))
    ciclo_id = cur.lastrowid
    logs.registrar("INFO", "ciclo", "ciclo iniciado", ciclo_id=ciclo_id, ts_dados=lote.ts,
                   lidas=r["lidas"])

    for motivo, bruto in lote.rejeitadas:
        con.execute("INSERT INTO quarentena (ts_execucao, origem, motivo, bruto) VALUES (?,?,?,?)",
                    (_agora(), origem, motivo, bruto))
        logs.registrar("WARN", "captura", "leitura em quarentena", ciclo_id=ciclo_id, motivo=motivo)
    con.commit()

    for leitura in lote.validas:
        motor = leitura["motor_id"]
        try:
            if not status.gravar_leitura(con, leitura):
                r["duplicadas"] += 1
                logs.registrar("INFO", "captura", "leitura duplicada ignorada", motor_id=motor, ts=leitura["ts"])
                continue
            r["gravadas"] += 1
            novo_estado, violacoes = avaliar(leitura)
            if leitura.get("estado_api") and leitura["estado_api"] != novo_estado:
                logs.registrar("WARN", "regras", "estado difere do calculado pela API", ciclo_id=ciclo_id,
                               motor_id=motor, estado_rpa=novo_estado, estado_api=leitura["estado_api"])
            anterior, novo = status.atualizar_status(con, motor, leitura["ts"], novo_estado, violacoes, ciclo_id)
            if anterior != novo:
                logs.registrar("INFO", "status", f"{motor}: {anterior} -> {novo}", ciclo_id=ciclo_id,
                               motor_id=motor, status_anterior=anterior, status_novo=novo)
            resumo = encerramento.gerir_evento(con, motor, leitura["ts"], novo, violacoes)
            if resumo["aberto"]:
                r["eventos_abertos"] += 1
                logs.registrar("INFO", "evento", "evento aberto e recomendação registrada",
                               ciclo_id=ciclo_id, motor_id=motor, evento_id=resumo["evento_id"])
            if resumo["fechado"]:
                r["eventos_fechados"] += 1
                logs.registrar("INFO", "evento", "evento resolvido", ciclo_id=ciclo_id,
                               motor_id=motor, evento_id=resumo["evento_id"])
            if resumo["encaminhado"]:
                logs.registrar("WARN", "evento", "evento encaminhado à equipe de manutenção",
                               ciclo_id=ciclo_id, motor_id=motor, evento_id=resumo["evento_id"])
            con.commit()
        except Exception as exc:  # noqa: BLE001 - isola a falha deste motor
            con.rollback()
            r["falhas"] += 1
            logs.registrar("ERROR", "ciclo", f"falha ao processar {motor}: {exc}",
                           ciclo_id=ciclo_id, motor_id=motor, erro=type(exc).__name__)

    try:
        n = rag_export.exportar(con, rag_saida)
        logs.registrar("INFO", "rag_export", "contexto exportado para o RAG", ciclo_id=ciclo_id, documentos=n)
    except Exception as exc:  # noqa: BLE001
        r["falhas"] += 1
        logs.registrar("ERROR", "rag_export", f"exportação falhou, ciclo segue: {exc}", ciclo_id=ciclo_id)
    try:
        rag_export.exportar_status(con, status_saida)
    except Exception as exc:  # noqa: BLE001
        r["falhas"] += 1
        logs.registrar("ERROR", "status_export", f"snapshot de status falhou, ciclo segue: {exc}", ciclo_id=ciclo_id)

    con.execute(
        "UPDATE execucoes SET finalizada_em=?, lidas=?, gravadas=?, duplicadas=?, quarentena=?,"
        " eventos_abertos=?, eventos_fechados=?, falhas=? WHERE id=?",
        (_agora(), r["lidas"], r["gravadas"], r["duplicadas"], r["quarentena"],
         r["eventos_abertos"], r["eventos_fechados"], r["falhas"], ciclo_id))
    con.commit()
    logs.registrar("INFO", "ciclo", "ciclo finalizado", ciclo_id=ciclo_id, **r)
    return r


def executar(fonte, db_path=config.DB_PADRAO, ciclos: int | None = None, intervalo_s: float = 0.0,
             rag_saida: Path = config.RAG_SAIDA, status_saida: Path | None = None) -> list[dict]:
    """Processa a fonte. Arquivo: um ciclo por instante. API: consulta a cada intervalo (polling).

    Falha da fonte (após as tentativas) encerra o ciclo de forma controlada, sem exceção.
    """
    status_saida = status_saida or Path(rag_saida).with_name("status_atual.json")
    con = db.conectar(db_path)
    status.garantir_motores(con)
    resultados: list[dict] = []
    try:
        if getattr(fonte, "continuo", False) and not getattr(fonte, "historico_horas", None):
            for i in range(ciclos or 1):
                for lote in fonte.ler():
                    resultados.append(executar_ciclo(con, lote, fonte.origem, rag_saida, status_saida))
                if intervalo_s and i < (ciclos or 1) - 1:
                    time.sleep(intervalo_s)
        else:
            lotes = fonte.ler()
            if ciclos:
                lotes = lotes[:ciclos]
            for i, lote in enumerate(lotes):
                resultados.append(executar_ciclo(con, lote, fonte.origem, rag_saida, status_saida))
                if intervalo_s and i < len(lotes) - 1:
                    time.sleep(intervalo_s)
    except Exception as exc:  # noqa: BLE001
        logs.registrar("ERROR", "captura", f"fonte indisponível após as tentativas: {exc}")
    finally:
        con.close()
    return resultados


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Pipeline de RPA do Forzy (Sprint 4)")
    p.add_argument("--csv", default=str(config.CSV_PADRAO), help="CSV de leituras simuladas")
    p.add_argument("--url", help="URL base da API de sensores do CP2, ex.: http://localhost:8000")
    p.add_argument("--historico-horas", type=int, help="com --url: reproduz o histórico (pontos a cada 5 min)")
    p.add_argument("--evidencia", default=str(config.EVIDENCIAS / "execucao_ponta_a_ponta.md"))
    p.add_argument("--rag", default=str(config.RAG_SAIDA))
    p.add_argument("--status", default=str(config.STATUS_SAIDA))
    p.add_argument("--db", default=str(config.DB_PADRAO))
    p.add_argument("--ciclos", type=int, help="processa só os N primeiros instantes")
    p.add_argument("--intervalo", type=float, default=0.0, help="segundos entre ciclos")
    p.add_argument("--simular-falha", type=int, default=0, metavar="N",
                   help="faz a base técnica falhar N vezes (demonstra retry/fallback)")
    p.add_argument("--resetar", action="store_true", help="apaga o banco e o log antes de rodar")
    p.add_argument("--log", default=str(config.LOG_PADRAO))
    p.add_argument("--sem-evidencia", action="store_true")
    a = p.parse_args(argv)

    if a.resetar:
        for f in (Path(a.db), Path(a.log), Path(a.rag), Path(a.status)):
            f.unlink(missing_ok=True)
    logs.configurar(a.log)
    suporte.simular_falhas(a.simular_falha)
    fonte = FonteHTTP(a.url, historico_horas=a.historico_horas) if a.url else FonteCSV(a.csv)
    res = executar(fonte, a.db, a.ciclos, a.intervalo, Path(a.rag), Path(a.status))
    if not a.sem_evidencia and res:
        from . import evidencia
        evidencia.gerar(a.db, Path(a.evidencia))
    return 0 if res else 1


if __name__ == "__main__":
    raise SystemExit(main())
