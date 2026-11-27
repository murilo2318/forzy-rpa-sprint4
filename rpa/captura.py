"""Captura e validação das leituras de sensores (CSV simulado ou endpoint HTTP)."""
import csv
import json
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from . import config
from .resiliencia import com_retry


@dataclass
class Lote:
    """Leituras de um mesmo instante (um ciclo do robô)."""
    ts: str
    validas: list[dict] = field(default_factory=list)
    rejeitadas: list[tuple[str, str]] = field(default_factory=list)  # (motivo, bruto)


def validar(linha: dict) -> dict:
    """Converte e valida uma linha. Levanta ValueError com o motivo da rejeição."""
    # Aceita o contrato da API do CP2 (tag, timestamp) e os nomes internos (motor_id, ts).
    motor = (linha.get("motor_id") or linha.get("tag") or "").strip()
    ts = (linha.get("ts") or linha.get("timestamp") or "").strip()
    if motor not in config.MOTORES:
        raise ValueError(f"motor desconhecido: '{motor}'")
    if not ts:
        raise ValueError("timestamp ausente")
    leitura = {"motor_id": motor, "ts": ts}
    if linha.get("estado_api"):
        leitura["estado_api"] = linha["estado_api"]
    for campo in config.CAMPOS:
        bruto = linha.get(campo)
        if bruto is None or str(bruto).strip() == "":
            raise ValueError(f"{campo} ausente")
        try:
            valor = float(str(bruto).replace(",", "."))
        except ValueError:
            raise ValueError(f"{campo} não numérico: '{bruto}'") from None
        lo, hi = config.FAIXAS_VALIDAS[campo]
        if not lo <= valor <= hi:
            raise ValueError(f"{campo} fora da faixa plausível: {valor}")
        leitura[campo] = valor
    return leitura


def agrupar(linhas: list[dict]) -> list[Lote]:
    """Valida cada linha e agrupa por timestamp, preservando a ordem cronológica."""
    lotes: dict[str, Lote] = {}
    for linha in linhas:
        ts = (linha.get("ts") or linha.get("timestamp") or "").strip() or "SEM_TS"
        lote = lotes.setdefault(ts, Lote(ts=ts))
        try:
            lote.validas.append(validar(linha))
        except ValueError as exc:
            lote.rejeitadas.append((str(exc), json.dumps(linha, ensure_ascii=False)))
    return [lotes[k] for k in sorted(lotes)]


class FonteCSV:
    """Lê um CSV com colunas: ts, motor_id e os cinco sensores."""

    def __init__(self, caminho: str | Path = config.CSV_PADRAO):
        self.caminho = Path(caminho)
        self.origem = f"csv:{self.caminho.name}"

    @com_retry("captura")
    def ler(self) -> list[Lote]:
        with self.caminho.open(newline="", encoding="utf-8") as f:
            return agrupar(list(csv.DictReader(f)))


class FonteHTTP:
    """Lê a API de sensores do CP2 (Forzy Sensor Monitoring API).

    - padrão: leitura atual de cada TAG (GET /v1/sensores/{tag}/leitura-atual), com o estado
      calculado pela API anexado para conferência cruzada;
    - com `historico_horas`: reproduz o histórico (GET /v1/sensores/{tag}/historico), um
      ponto a cada 5 minutos, o que gera vários ciclos a partir de uma única consulta.
    """

    continuo = True  # cada chamada a ler() busca dados novos

    def __init__(self, base_url: str = config.URL_API_PADRAO, timeout: float = 5.0,
                 historico_horas: int | None = None):
        self.base_url, self.timeout, self.historico_horas = base_url.rstrip("/"), timeout, historico_horas
        self.origem = f"http:{self.base_url}"

    def _get(self, caminho: str):
        req = urllib.request.Request(self.base_url + caminho, headers={
            "X-Feature": "rpa-sprint4", "X-Session-Id": "rpa-forzy"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310
            return json.loads(resp.read().decode("utf-8"))

    @com_retry("captura")
    def ler(self) -> list[Lote]:
        tags = self._get("/v1/sensores")["tags"]
        linhas: list[dict] = []
        for tag in tags:
            if self.historico_horas:
                pontos = self._get(f"/v1/sensores/{tag}/historico?horas={self.historico_horas}")["pontos"]
                linhas += pontos
            else:
                d = self._get(f"/v1/sensores/{tag}/leitura-atual")
                linhas.append({**d["leitura"], "estado_api": d.get("estado")})
        return agrupar(linhas)
