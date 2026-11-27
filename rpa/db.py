"""Camada SQLite: esquema e conexão."""
import sqlite3
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS motores (
    id TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'saudavel',
    atualizado_em TEXT,
    seq_normal INTEGER NOT NULL DEFAULT 0,
    seq_critico INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS leituras (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    motor_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    temp_c REAL, vibracao_mms REAL, corrente_a REAL, tensao_v REAL, rotacao_rpm REAL,
    UNIQUE (motor_id, ts)
);
CREATE TABLE IF NOT EXISTS historico_status (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    motor_id TEXT NOT NULL, ts TEXT NOT NULL,
    status_anterior TEXT, status_novo TEXT NOT NULL,
    motivo TEXT, ciclo_id INTEGER
);
CREATE TABLE IF NOT EXISTS eventos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    motor_id TEXT NOT NULL,
    aberto_em TEXT NOT NULL,
    fechado_em TEXT,
    severidade_max TEXT NOT NULL,
    estado TEXT NOT NULL,          -- ABERTO | EM_TRATAMENTO | RESOLVIDO | ENCAMINHADO
    resolucao TEXT
);
CREATE TABLE IF NOT EXISTS eventos_trilha (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    evento_id INTEGER NOT NULL, ts TEXT NOT NULL,
    de_estado TEXT, para_estado TEXT NOT NULL,
    ator TEXT NOT NULL, detalhe TEXT
);
CREATE TABLE IF NOT EXISTS recomendacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    evento_id INTEGER NOT NULL, ts TEXT NOT NULL,
    grandeza TEXT NOT NULL, nivel TEXT NOT NULL,
    valor REAL, procedimento TEXT NOT NULL, prazo TEXT, fonte TEXT,
    UNIQUE (evento_id, grandeza, nivel)
);
CREATE TABLE IF NOT EXISTS quarentena (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_execucao TEXT NOT NULL, origem TEXT, motivo TEXT NOT NULL, bruto TEXT
);
CREATE TABLE IF NOT EXISTS execucoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_dados TEXT, iniciada_em TEXT, finalizada_em TEXT,
    lidas INTEGER DEFAULT 0, gravadas INTEGER DEFAULT 0, duplicadas INTEGER DEFAULT 0,
    quarentena INTEGER DEFAULT 0, eventos_abertos INTEGER DEFAULT 0,
    eventos_fechados INTEGER DEFAULT 0, falhas INTEGER DEFAULT 0
);
"""


def conectar(caminho: str | Path) -> sqlite3.Connection:
    if str(caminho) != ":memory:":
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(caminho))
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con
