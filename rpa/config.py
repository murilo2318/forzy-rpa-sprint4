"""Configuração central: caminhos, limites dos sensores e parâmetros do fluxo."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"
LOGS = RAIZ / "logs"
EVIDENCIAS = RAIZ / "evidencias"

DB_PADRAO = DATA / "forzy_rpa.db"
CSV_PADRAO = DATA / "leituras_simuladas.csv"
BASE_CONHECIMENTO = DATA / "base_conhecimento.json"
RAG_SAIDA = DATA / "rag_contexto.jsonl"
STATUS_SAIDA = DATA / "status_atual.json"
LOG_PADRAO = LOGS / "rpa.jsonl"

CAMPOS = ["temp_c", "vibracao_mms", "corrente_a", "tensao_v", "rotacao_rpm"]

# Limites (atenção, crítico) dos sensores do Forzy (iguais aos do rules_engine da Sprint 3). Tensão e rotação são apenas
# validadas por faixa plausível: não há limite operacional definido para elas.
LIMITES = {
    "temp_c": (75.0, 90.0),
    "vibracao_mms": (4.5, 7.1),
    "corrente_a": (46.0, 51.0),
}

# Faixas físicas plausíveis: fora delas a leitura é tratada como erro de sensor.
FAIXAS_VALIDAS = {
    "temp_c": (-20.0, 200.0),
    "vibracao_mms": (0.0, 50.0),
    "corrente_a": (0.0, 500.0),
    "tensao_v": (0.0, 1000.0),
    "rotacao_rpm": (0.0, 10000.0),
}

MOTORES = ["MTR-001", "MTR-002", "MTR-003", "MTR-004"]
URL_API_PADRAO = "http://localhost:8000"

# Estados do motor: mesmo contrato do rules_engine da Sprint 3 / API do CP2.
#   saudavel   -> todas as grandezas abaixo do limite de atenção
#   atencao    -> alguma grandeza >= limite de atenção
#   critico    -> alguma grandeza >= limite crítico
#   manutencao -> motor parado (rotação e corrente = 0); não é anomalia
ESTADOS = ("saudavel", "atencao", "critico", "manutencao")
ANOMALIAS = ("atencao", "critico")          # estados que abrem evento
GRAVIDADE = {"saudavel": 0, "manutencao": 0, "atencao": 1, "critico": 2}

# Ciclo de vida do evento
CICLOS_NORMAIS_PARA_RESOLVER = 2     # normal por N ciclos seguidos => RESOLVIDO (automático)
CICLOS_CRITICOS_PARA_ENCAMINHAR = 2  # crítico por N ciclos seguidos => ENCAMINHADO (humano)

# Resiliência
TENTATIVAS = 3
ESPERA_S = 0.0  # em produção use 1-2 s; zero deixa a simulação e os testes rápidos
