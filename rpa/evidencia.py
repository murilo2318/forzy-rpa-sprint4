"""Gera a evidência de execução ponta a ponta a partir do banco (Markdown)."""
from pathlib import Path

from . import config, db


def gerar(db_path=config.DB_PADRAO, saida: Path = config.EVIDENCIAS / "execucao_ponta_a_ponta.md",
          titulo: str = "Evidência de execução ponta a ponta") -> Path:
    con = db.conectar(db_path)
    L = [f"# {titulo}", "",
         "Gerado automaticamente a partir do banco SQLite. Cadeia comprovada por evento: "
         "**alerta detectado → status atualizado → recomendação técnica registrada**.", ""]

    L += ["## Execuções (ciclos)", "",
          "| Ciclo | Instante dos dados | Lidas | Gravadas | Duplicadas | Quarentena | Eventos abertos | Resolvidos | Falhas |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in con.execute("SELECT * FROM execucoes ORDER BY id"):
        L.append(f"| {r['id']} | {r['ts_dados']} | {r['lidas']} | {r['gravadas']} | {r['duplicadas']} | "
                 f"{r['quarentena']} | {r['eventos_abertos']} | {r['eventos_fechados']} | {r['falhas']} |")

    L += ["", "## Eventos", ""]
    for ev in con.execute("SELECT * FROM eventos ORDER BY id"):
        L += [f"### Evento {ev['id']} — {ev['motor_id']} ({ev['estado']})", "",
              f"- Aberto em {ev['aberto_em']}; severidade máxima: **{ev['severidade_max']}**"
              + (f"; fechado em {ev['fechado_em']}" if ev["fechado_em"] else ""),
              f"- Resolução: {ev['resolucao'] or 'em andamento'}", "", "**1. Alerta detectado e status atualizado**", "",
              "| Instante | De | Para | Motivo |", "|---|---|---|---|"]
        for h in con.execute("SELECT * FROM historico_status WHERE motor_id=? AND ts>=? ORDER BY id",
                             (ev["motor_id"], ev["aberto_em"])):
            L.append(f"| {h['ts']} | {h['status_anterior']} | {h['status_novo']} | {h['motivo']} |")
        L += ["", "**2. Recomendação técnica registrada**", "", "| Grandeza | Nível | Valor | Procedimento | Prazo | Fonte |",
              "|---|---|---|---|---|---|"]
        for r in con.execute("SELECT * FROM recomendacoes WHERE evento_id=? ORDER BY id", (ev["id"],)):
            L.append(f"| {r['grandeza']} | {r['nivel']} | {r['valor']:g} | {r['procedimento']} | {r['prazo']} | {r['fonte']} |")
        L += ["", "**3. Trilha do ciclo de vida**", "", "| Instante | De | Para | Ator | Detalhe |", "|---|---|---|---|---|"]
        for t in con.execute("SELECT * FROM eventos_trilha WHERE evento_id=? ORDER BY id", (ev["id"],)):
            L.append(f"| {t['ts']} | {t['de_estado'] or '—'} | {t['para_estado']} | {t['ator']} | {t['detalhe']} |")
        L.append("")

    L += ["## Estado final dos motores", "", "| Motor | Estado | Atualizado em |", "|---|---|---|"]
    for m in con.execute("SELECT * FROM motores ORDER BY id"):
        L.append(f"| {m['id']} | {m['status']} | {m['atualizado_em']} |")

    L += ["", "## Leituras em quarentena", "", "| Motivo | Linha bruta |", "|---|---|"]
    q = con.execute("SELECT motivo, bruto FROM quarentena ORDER BY id").fetchall()
    L += [f"| {r['motivo']} | `{r['bruto']}` |" for r in q] or ["| — | — |"]
    con.close()
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text("\n".join(L) + "\n", encoding="utf-8")
    return saida
