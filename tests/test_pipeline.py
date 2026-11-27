import json

import pytest

from rpa import config, db, logs, suporte
from rpa.captura import FonteCSV, FonteHTTP, validar
from rpa.orquestrador import executar
from rpa.regras import avaliar


@pytest.fixture(autouse=True)
def _silencio():
    logs.configurar(None, console=False)
    suporte.simular_falhas(0)
    yield
    suporte.simular_falhas(0)


def leitura(temp=60, vib=2, cor=40, rpm=1760):
    return {"motor_id": "MTR-001", "ts": "t", "temp_c": temp, "vibracao_mms": vib,
            "corrente_a": cor, "tensao_v": 380, "rotacao_rpm": rpm}


@pytest.mark.parametrize("args,esperado", [
    (dict(), "saudavel"),
    (dict(vib=4.5), "atencao"),
    (dict(temp=76, cor=47), "atencao"),
    (dict(temp=90), "critico"),
    (dict(vib=7.1, temp=60), "critico"),
    (dict(cor=51), "critico"),
    (dict(cor=0, rpm=0, temp=28), "manutencao"),   # motor parado, mesmo contrato do rules_engine
])
def test_estado_igual_ao_contrato_da_sprint3(args, esperado):
    assert avaliar(leitura(**args))[0] == esperado


def test_contrato_da_api_aceita_tag_e_timestamp():
    l = validar({"tag": "MTR-001", "timestamp": "2026-11-25 08:00", "temp_c": 60, "vibracao_mms": 2,
                 "corrente_a": 40, "tensao_v": 380, "rotacao_rpm": 1760})
    assert l["motor_id"] == "MTR-001" and l["ts"] == "2026-11-25 08:00"


@pytest.mark.parametrize("campo,valor", [("temp_c", "ERR"), ("temp_c", ""), ("temp_c", "500"),
                                          ("motor_id", "MTR-999")])
def test_validacao_rejeita(campo, valor):
    linha = {**leitura(), campo: valor}
    with pytest.raises(ValueError):
        validar(linha)


def rodar(tmp_path, **kw):
    dbp = tmp_path / "t.db"
    res = executar(FonteCSV(), dbp, rag_saida=tmp_path / "rag.jsonl", **kw)
    return dbp, res


def test_ponta_a_ponta_alerta_status_recomendacao(tmp_path):
    dbp, res = rodar(tmp_path)
    con = db.conectar(dbp)
    assert len(res) == 8 and sum(r["falhas"] for r in res) == 0
    mtr4 = con.execute("SELECT * FROM eventos WHERE motor_id='MTR-004'").fetchone()
    assert mtr4["severidade_max"] == "critico"
    assert con.execute("SELECT status FROM motores WHERE id='MTR-004'").fetchone()[0] == "critico"
    assert con.execute("SELECT status FROM motores WHERE id='MTR-002'").fetchone()[0] == "manutencao"
    hist = con.execute("SELECT COUNT(*) FROM historico_status WHERE motor_id='MTR-004'").fetchone()[0]
    recs = con.execute("SELECT COUNT(*) FROM recomendacoes WHERE evento_id=?", (mtr4["id"],)).fetchone()[0]
    assert hist >= 2 and recs >= 3


def test_ciclo_de_vida_resolvido_e_encaminhado(tmp_path):
    dbp, _ = rodar(tmp_path)
    con = db.conectar(dbp)
    estados = {r["motor_id"]: r["estado"] for r in con.execute("SELECT motor_id, estado FROM eventos")}
    assert estados == {"MTR-004": "ENCAMINHADO", "MTR-001": "EM_TRATAMENTO", "MTR-003": "RESOLVIDO"}
    # motor parado (manutencao) não é anomalia: não abre evento
    assert con.execute("SELECT COUNT(*) FROM eventos WHERE motor_id='MTR-002'").fetchone()[0] == 0
    trilha = con.execute("SELECT para_estado FROM eventos_trilha t JOIN eventos e ON e.id=t.evento_id"
                         " WHERE e.motor_id='MTR-003' ORDER BY t.id").fetchall()
    assert [t[0] for t in trilha][:2] == ["ABERTO", "EM_TRATAMENTO"] and trilha[-1][0] == "RESOLVIDO"


def test_quarentena_e_duplicata(tmp_path):
    dbp, res = rodar(tmp_path)
    con = db.conectar(dbp)
    assert con.execute("SELECT COUNT(*) FROM quarentena").fetchone()[0] == 3
    assert sum(r["duplicadas"] for r in res) == 1


def test_idempotencia_reprocessar_nao_duplica(tmp_path):
    dbp, _ = rodar(tmp_path)
    con = db.conectar(dbp)
    antes = [con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
             for t in ("leituras", "eventos", "recomendacoes", "historico_status", "eventos_trilha")]
    estado = [tuple(r) for r in con.execute("SELECT id, estado FROM eventos ORDER BY id")]
    con.close()
    executar(FonteCSV(), dbp, rag_saida=tmp_path / "rag.jsonl")
    con = db.conectar(dbp)
    depois = [con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("leituras", "eventos", "recomendacoes", "historico_status", "eventos_trilha")]
    assert antes == depois
    assert estado == [tuple(r) for r in con.execute("SELECT id, estado FROM eventos ORDER BY id")]


def test_retry_recupera_falha_transitoria(tmp_path):
    suporte.simular_falhas(2)  # 2 falhas < 3 tentativas: a 3ª funciona
    dbp, _ = rodar(tmp_path)
    con = db.conectar(dbp)
    fontes = {r[0] for r in con.execute("SELECT fonte FROM recomendacoes")}
    assert not any("fallback" in f for f in fontes)


def test_fallback_quando_base_tecnica_fica_fora(tmp_path):
    suporte.simular_falhas(3)  # esgota as tentativas do primeiro evento
    dbp, res = rodar(tmp_path)
    con = db.conectar(dbp)
    fontes = [r[0] for r in con.execute("SELECT fonte FROM recomendacoes ORDER BY id")]
    assert any("fallback" in f for f in fontes)         # o fluxo seguiu com procedimento genérico
    assert con.execute("SELECT COUNT(*) FROM eventos").fetchone()[0] == 3  # nenhum evento perdido
    assert len(res) == 8


def test_exportacao_rag(tmp_path):
    rodar(tmp_path)
    docs = [json.loads(l) for l in (tmp_path / "rag.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {d["motor_id"] for d in docs} == {"MTR-001", "MTR-003", "MTR-004"}
    d4 = next(d for d in docs if d["motor_id"] == "MTR-004")
    assert d4["recomendacoes"] and d4["trilha"] and d4["leituras"] and "MTR-004" in d4["texto"]


def test_fonte_indisponivel_nao_derruba(tmp_path):
    res = executar(FonteHTTP("http://127.0.0.1:9", timeout=0.2), tmp_path / "x.db",
                   rag_saida=tmp_path / "r.jsonl")
    assert res == []


def test_snapshot_de_status_para_a_interface(tmp_path):
    rodar(tmp_path)
    dados = {d["equipamento_id"]: d for d in json.loads((tmp_path / "status_atual.json").read_text(encoding="utf-8"))}
    assert dados["MTR-004"]["estado"] == "critico" and dados["MTR-004"]["aguardando_atuacao_humana"]
    assert dados["MTR-004"]["recomendacao"] and dados["MTR-004"]["modelo"] == "ABB M2BAX 200MLA"
    assert dados["MTR-002"]["estado"] == "manutencao" and dados["MTR-002"]["evento_id"] is None


def test_limites_do_forzy():
    assert config.LIMITES == {"temp_c": (75.0, 90.0), "vibracao_mms": (4.5, 7.1), "corrente_a": (46.0, 51.0)}
