"""Retry com espera progressiva para etapas sujeitas a falha transitória."""
import time
from functools import wraps

from . import config, logs


def com_retry(etapa: str, tentativas: int | None = None, espera_s: float | None = None):
    """Repete a função em caso de exceção; registra cada falha e relança na última."""
    def decorador(fn):
        @wraps(fn)
        def interno(*args, **kwargs):
            n = tentativas or config.TENTATIVAS
            pausa = config.ESPERA_S if espera_s is None else espera_s
            for i in range(1, n + 1):
                try:
                    return fn(*args, **kwargs)
                except Exception as exc:  # noqa: BLE001 - qualquer falha da etapa deve ser tratada
                    logs.registrar(
                        "WARN" if i < n else "ERROR", etapa,
                        f"falha na tentativa {i}/{n}: {exc}",
                        tentativa=i, erro=type(exc).__name__,
                    )
                    if i == n:
                        raise
                    time.sleep(pausa * i)
        return interno
    return decorador
