"""Persistência de leituras e sincronização do estado dos motores."""
import sqlite3

from . import config
from .regras import Violacao, motivo


def garantir_motores(con: sqlite3.Connection) -> None:
    for m in config.MOTORES:
        con.execute("INSERT OR IGNORE INTO motores (id) VALUES (?)", (m,))
    con.commit()


def gravar_leitura(con: sqlite3.Connection, leitura: dict) -> bool:
    """Grava a leitura de forma idempotente. Retorna False se já existia (duplicada)."""
    cols = ["motor_id", "ts", *config.CAMPOS]
    cur = con.execute(
        f"INSERT OR IGNORE INTO leituras ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
        [leitura[c] for c in cols],
    )
    return cur.rowcount == 1


def atualizar_status(con: sqlite3.Connection, motor_id: str, ts: str, novo: str,
                     violacoes: list[Violacao], ciclo_id: int) -> tuple[str, str]:
    """Atualiza o estado do motor e o histórico. Retorna (estado_anterior, estado_novo)."""
    atual = con.execute("SELECT status, seq_normal, seq_critico FROM motores WHERE id=?",
                        (motor_id,)).fetchone()
    anterior = atual["status"]
    seq_normal = atual["seq_normal"] + 1 if novo == "saudavel" else 0
    seq_critico = atual["seq_critico"] + 1 if novo == "critico" else 0
    con.execute(
        "UPDATE motores SET status=?, atualizado_em=?, seq_normal=?, seq_critico=? WHERE id=?",
        (novo, ts, seq_normal, seq_critico, motor_id),
    )
    if novo != anterior:
        con.execute(
            "INSERT INTO historico_status (motor_id, ts, status_anterior, status_novo, motivo, ciclo_id)"
            " VALUES (?,?,?,?,?,?)",
            (motor_id, ts, anterior, novo, motivo(novo, violacoes), ciclo_id),
        )
    return anterior, novo
