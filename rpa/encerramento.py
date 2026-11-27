"""Ciclo de vida do evento: abertura, tratamento, resolução ou encaminhamento (com trilha).

Só 'atencao' e 'critico' abrem evento. 'manutencao' (motor parado) não é anomalia: não abre
evento e mantém aberto o que já existir, sem resolver sozinho.
"""
import sqlite3

from . import config
from .regras import Violacao
from . import suporte

ABERTOS = ("ABERTO", "EM_TRATAMENTO", "ENCAMINHADO")


def _trilha(con, evento_id, ts, de, para, ator, detalhe):
    con.execute(
        "INSERT INTO eventos_trilha (evento_id, ts, de_estado, para_estado, ator, detalhe) VALUES (?,?,?,?,?,?)",
        (evento_id, ts, de, para, ator, detalhe),
    )


def evento_aberto(con: sqlite3.Connection, motor_id: str):
    return con.execute(
        f"SELECT * FROM eventos WHERE motor_id=? AND estado IN ({','.join('?' * len(ABERTOS))})"
        " ORDER BY id DESC LIMIT 1", (motor_id, *ABERTOS)).fetchone()


def gerir_evento(con: sqlite3.Connection, motor_id: str, ts: str, status: str,
                 violacoes: list[Violacao]) -> dict:
    """Aplica as regras do ciclo de vida. Retorna um resumo do que aconteceu."""
    resumo = {"aberto": False, "fechado": False, "encaminhado": False, "evento_id": None}
    ev = evento_aberto(con, motor_id)
    m = con.execute("SELECT seq_normal, seq_critico FROM motores WHERE id=?", (motor_id,)).fetchone()

    if status in config.ANOMALIAS:
        if ev is None:
            cur = con.execute(
                "INSERT INTO eventos (motor_id, aberto_em, severidade_max, estado) VALUES (?,?,?,'ABERTO')",
                (motor_id, ts, status))
            eid = cur.lastrowid
            _trilha(con, eid, ts, None, "ABERTO", "rpa", f"anomalia detectada: estado {status}")
            suporte.recomendar(con, eid, ts, violacoes)
            con.execute("UPDATE eventos SET estado='EM_TRATAMENTO' WHERE id=?", (eid,))
            _trilha(con, eid, ts, "ABERTO", "EM_TRATAMENTO", "rpa", "recomendação técnica registrada")
            resumo.update(aberto=True, evento_id=eid)
            ev = con.execute("SELECT * FROM eventos WHERE id=?", (eid,)).fetchone()
        else:
            eid = ev["id"]
            resumo["evento_id"] = eid
            if config.GRAVIDADE[status] > config.GRAVIDADE[ev["severidade_max"]]:
                con.execute("UPDATE eventos SET severidade_max=? WHERE id=?", (status, eid))
                _trilha(con, eid, ts, ev["estado"], ev["estado"], "rpa",
                        f"severidade subiu de {ev['severidade_max']} para {status}")
            novas = suporte.recomendar(con, eid, ts, violacoes)
            if novas:
                _trilha(con, eid, ts, ev["estado"], ev["estado"], "rpa",
                        f"{novas} nova(s) recomendação(ões) registrada(s)")
        # crítico persistente: a automação não resolve, encaminha para equipe humana
        if (ev["estado"] == "EM_TRATAMENTO" and status == "critico"
                and m["seq_critico"] >= config.CICLOS_CRITICOS_PARA_ENCAMINHAR):
            con.execute("UPDATE eventos SET estado='ENCAMINHADO', resolucao=? WHERE id=?",
                        ("criticidade persistente: encaminhado à equipe de manutenção", ev["id"]))
            _trilha(con, ev["id"], ts, "EM_TRATAMENTO", "ENCAMINHADO", "rpa",
                    f"crítico por {m['seq_critico']} ciclos seguidos; aguardando atuação humana")
            resumo["encaminhado"] = True
    elif status == "saudavel" and ev is not None and ev["estado"] == "EM_TRATAMENTO" \
            and m["seq_normal"] >= config.CICLOS_NORMAIS_PARA_RESOLVER:
        con.execute("UPDATE eventos SET estado='RESOLVIDO', fechado_em=?, resolucao=? WHERE id=?",
                    (ts, f"estado saudável por {m['seq_normal']} ciclos seguidos", ev["id"]))
        _trilha(con, ev["id"], ts, "EM_TRATAMENTO", "RESOLVIDO", "rpa",
                f"saudável por {m['seq_normal']} ciclos seguidos")
        resumo.update(fechado=True, evento_id=ev["id"])
    return resumo
