# Forzy — Pipeline Integrado de RPA (Sprint 4)

> Robô que lê os sensores dos motores, atualiza o estado, aciona o suporte técnico, alimenta o assistente/RAG e registra o ciclo de vida de cada falha, sem intervenção manual.

## Contexto

FIAP, Challenge, Sprint 4 (Integração da Solução e Suporte Operacional), disciplina de RPA. O Forzy é o Digital Twin de motores industriais; este repositório consolida as automações em um único fluxo ponta a ponta:

**anomalia detectada → estado atualizado → recomendação técnica registrada → evento encerrado ou encaminhado**

O pipeline segue o contrato do projeto já entregue (Sprint 3 e CP2): mesmos limites de sensores, mesmos estados (`saudavel`, `atencao`, `critico`, `manutencao`), mesmas recomendações e prazos do `nlp_summary`, mesmo formato de leitura da API de sensores.

## Tecnologias

Python 3.10+ (somente biblioteca padrão no pipeline), SQLite, pytest, pandas e Jupyter (apenas testes e notebook).

## Como executar

```bash
python -m rpa --resetar                                   # 8 ciclos do CSV simulado + evidência
python -m rpa --resetar --simular-falha 4                 # base técnica fora do ar: retry e fallback
python -m rpa --url http://localhost:8000                 # lê a API de sensores do CP2 (leitura atual)
python -m rpa --url http://localhost:8000 --historico-horas 1   # reproduz o histórico da API (12 ciclos)
python -m pytest -q                                       # 22 testes
```

A API do CP2 está no repositório `forzy-sprint3`, pasta `cp2-observabilidade` (`uvicorn backend.main:app --port 8000`).

No Colab, abra `notebooks/forzy_rpa_sprint4.ipynb` e execute as células em ordem (ele clona o repositório).

## Fluxo de cada ciclo

| Etapa | Módulo | O que faz |
|---|---|---|
| Captura e validação | `rpa/captura.py` | Lê CSV ou a API do CP2, valida tipo e faixa, envia leituras inválidas à quarentena |
| Regras | `rpa/regras.py` | Calcula o estado com os limites do Forzy (temp 75/90, vibração 4,5/7,1, corrente 46/51) |
| Estado | `rpa/status.py` | Grava a leitura de forma idempotente, atualiza o motor e o histórico de estados |
| Suporte | `rpa/suporte.py` | Cruza a anomalia com a base técnica e registra o procedimento e o prazo recomendados |
| Evento e encerramento | `rpa/encerramento.py` | Abre o evento, resolve ao normalizar ou encaminha se o crítico persistir, com trilha |
| Dados para o RAG e interface | `rpa/rag_export.py` | Exporta `rag_contexto.jsonl` (um documento por evento) e `status_atual.json` |
| Orquestração | `rpa/orquestrador.py` | Executa os ciclos e isola falhas por motor e por etapa |

**Estados** (iguais ao `rules_engine` da Sprint 3): `atencao` se alguma grandeza atinge o limite de atenção, `critico` se atinge o crítico, `manutencao` se o motor está parado (rotação e corrente zero) e `saudavel` nos demais casos. Só `atencao` e `critico` abrem evento; motor parado não é tratado como anomalia.

**Ciclo de vida do evento:** `ABERTO → EM_TRATAMENTO → RESOLVIDO` (2 ciclos saudáveis seguidos) ou `→ ENCAMINHADO` (2 ciclos críticos seguidos, aguarda atuação humana; a automação nunca fecha um evento encaminhado). Cada transição fica na trilha `eventos_trilha`.

**Integração com a interface:** `data/status_atual.json` é regravado a cada ciclo com o estado de cada motor no formato do objeto `Alert` do `alert_provider` (equipamento, modelo, local, estado, severidade, recomendação, prazo, desvios), mais o evento aberto e a indicação de atuação humana pendente. É o ponto de leitura para o Streamlit; a tela do front não foi alterada neste repositório.

## Resiliência

- Retry com espera progressiva na captura, na base técnica e nas exportações.
- Base técnica indisponível: o evento recebe um procedimento genérico (fallback) e o fluxo continua.
- Falha em um motor é isolada (rollback) e não derruba os demais; API ou arquivo indisponível encerra a execução de forma controlada.
- Reprocessar a mesma fonte não duplica leituras, eventos nem recomendações.
- Exportações por troca atômica de arquivo, para o RAG nunca ler um arquivo pela metade.
- Com a API, o estado calculado pelo robô é conferido contra o estado devolvido por ela; divergência vira alerta no log.

## Evidências de execução

| Arquivo | O que comprova |
|---|---|
| `evidencias/execucao_ponta_a_ponta.md` | Cenário simulado de 8 ciclos: tabelas por evento com estado, recomendação e trilha |
| `evidencias/execucao_api_cp2.md` | Execução contra a API real do CP2 (histórico de 1 hora, 12 ciclos) |
| `data/forzy_rpa.db`, `data/forzy_rpa_api.db` | Bancos SQLite resultantes |
| `logs/rpa.jsonl`, `logs/rpa_api_cp2.jsonl` | Logs estruturados das duas execuções |
| `logs/rpa_falha_simulada.jsonl` | Execução com a base técnica fora do ar (retry e fallback) |
| `data/rag_contexto*.jsonl`, `data/status_atual*.json` | Dados entregues ao assistente e à interface |

O cenário simulado cobre: motor parado (MTR-002, sem evento), anomalia que se resolve (MTR-003), crítico persistente encaminhado (MTR-004), anomalia recente em tratamento (MTR-001), leitura duplicada, leitura não numérica, campo ausente e motor desconhecido.

## Estrutura do repositório

```
rpa/            código do pipeline (um módulo por etapa)
data/           CSV simulado, base técnica, bancos e saídas para RAG e interface
tests/          22 testes automatizados
notebooks/      notebook executável no Colab
evidencias/     relatórios das execuções
logs/           logs estruturados (JSON Lines)
```

## Limitações conhecidas

- A base técnica (`data/base_conhecimento.json`) reaproveita os procedimentos do `nlp_summary` da Sprint 3; ela não contém manual de fabricante.
- A API do CP2 gera dados simulados; os estados evoluem pelo histórico, não por falhas reais.
- Tensão e rotação são validadas por faixa, mas não têm limite operacional definido.

## Integrantes

- Murilo de Faria Benhossi — linkedin.com/in/murilo-benhossi
- Pedro Leal Murad
- Nicolas Lemos Ribeiro
- Ricardo de Paiva Melo
- Luís Fernando de Oliveira Salgado
- Jonas Alaf
