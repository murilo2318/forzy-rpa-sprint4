"""Log estruturado em JSON Lines (um objeto por linha)."""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

_logger = logging.getLogger("forzy.rpa")
_arquivo: Path | None = None


def configurar(caminho: Path | None, console: bool = True) -> None:
    global _arquivo
    _arquivo = Path(caminho) if caminho else None
    if _arquivo:
        _arquivo.parent.mkdir(parents=True, exist_ok=True)
    _logger.handlers.clear()
    _logger.setLevel(logging.INFO)
    _logger.propagate = False
    if console:
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter("%(message)s"))
        _logger.addHandler(h)


def registrar(nivel: str, etapa: str, mensagem: str, **campos) -> dict:
    """Escreve um registro estruturado no arquivo (se configurado) e no console."""
    reg = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "nivel": nivel,
        "etapa": etapa,
        "mensagem": mensagem,
        **campos,
    }
    linha = json.dumps(reg, ensure_ascii=False)
    if _arquivo:
        with _arquivo.open("a", encoding="utf-8") as f:
            f.write(linha + "\n")
    getattr(_logger, "error" if nivel == "ERROR" else "info")(linha)
    return reg
