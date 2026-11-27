# Evidência de execução ponta a ponta

Gerado automaticamente a partir do banco SQLite. Cadeia comprovada por evento: **alerta detectado → status atualizado → recomendação técnica registrada**.

## Execuções (ciclos)

| Ciclo | Instante dos dados | Lidas | Gravadas | Duplicadas | Quarentena | Eventos abertos | Resolvidos | Falhas |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-11-27 02:11 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 2 | 2026-11-27 02:16 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 3 | 2026-11-27 02:21 | 4 | 4 | 0 | 0 | 1 | 0 | 0 |
| 4 | 2026-11-27 02:26 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 5 | 2026-11-27 02:31 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 6 | 2026-11-27 02:36 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 7 | 2026-11-27 02:41 | 4 | 4 | 0 | 0 | 1 | 0 | 0 |
| 8 | 2026-11-27 02:46 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 9 | 2026-11-27 02:51 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 10 | 2026-11-27 02:56 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 11 | 2026-11-27 03:01 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| 12 | 2026-11-27 03:06 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |

## Eventos

### Evento 1 — MTR-004 (ENCAMINHADO)

- Aberto em 2026-11-27 02:21; severidade máxima: **critico**
- Resolução: criticidade persistente: encaminhado à equipe de manutenção

**1. Alerta detectado e status atualizado**

| Instante | De | Para | Motivo |
|---|---|---|---|
| 2026-11-27 02:21 | saudavel | atencao | vibracao_mms=4.7 (>= 4.5, atencao) |
| 2026-11-27 02:51 | atencao | critico | temp_c=94.14 (>= 90, critico); vibracao_mms=9.29 (>= 7.1, critico); corrente_a=46.59 (>= 46, atencao) |

**2. Recomendação técnica registrada**

| Grandeza | Nível | Valor | Procedimento | Prazo | Fonte |
|---|---|---|---|---|---|
| vibracao_mms | atencao | 4.7 | Agendar inspecao preventiva de rolamentos. Tendencia de vibracao em elevacao. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| temp_c | atencao | 77.15 | Monitorar temperatura de perto e checar ventilacao nas proximas horas. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| corrente_a | atencao | 46.51 | Acompanhar consumo de corrente; avaliar condicao de carga do equipamento. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| temp_c | critico | 94.14 | Reduzir carga imediatamente e inspecionar sistema de ventilacao/refrigeracao. Risco de dano ao isolamento. | em ate 24h | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| vibracao_mms | critico | 9.29 | Parar o motor e inspecionar rolamentos e alinhamento do eixo. Vibracao em nivel de falha iminente. | em ate 24h | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |

**3. Trilha do ciclo de vida**

| Instante | De | Para | Ator | Detalhe |
|---|---|---|---|---|
| 2026-11-27 02:21 | — | ABERTO | rpa | anomalia detectada: estado atencao |
| 2026-11-27 02:21 | ABERTO | EM_TRATAMENTO | rpa | recomendação técnica registrada |
| 2026-11-27 02:26 | EM_TRATAMENTO | EM_TRATAMENTO | rpa | 1 nova(s) recomendação(ões) registrada(s) |
| 2026-11-27 02:46 | EM_TRATAMENTO | EM_TRATAMENTO | rpa | 1 nova(s) recomendação(ões) registrada(s) |
| 2026-11-27 02:51 | EM_TRATAMENTO | EM_TRATAMENTO | rpa | severidade subiu de atencao para critico |
| 2026-11-27 02:51 | EM_TRATAMENTO | EM_TRATAMENTO | rpa | 2 nova(s) recomendação(ões) registrada(s) |
| 2026-11-27 02:56 | EM_TRATAMENTO | ENCAMINHADO | rpa | crítico por 2 ciclos seguidos; aguardando atuação humana |

### Evento 2 — MTR-003 (EM_TRATAMENTO)

- Aberto em 2026-11-27 02:41; severidade máxima: **atencao**
- Resolução: em andamento

**1. Alerta detectado e status atualizado**

| Instante | De | Para | Motivo |
|---|---|---|---|
| 2026-11-27 02:41 | saudavel | atencao | temp_c=75.13 (>= 75, atencao) |
| 2026-11-27 02:46 | atencao | saudavel | todas as grandezas dentro dos limites |
| 2026-11-27 02:51 | saudavel | atencao | vibracao_mms=4.54 (>= 4.5, atencao) |

**2. Recomendação técnica registrada**

| Grandeza | Nível | Valor | Procedimento | Prazo | Fonte |
|---|---|---|---|---|---|
| temp_c | atencao | 75.13 | Monitorar temperatura de perto e checar ventilacao nas proximas horas. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| vibracao_mms | atencao | 4.54 | Agendar inspecao preventiva de rolamentos. Tendencia de vibracao em elevacao. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| corrente_a | atencao | 47.01 | Acompanhar consumo de corrente; avaliar condicao de carga do equipamento. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |

**3. Trilha do ciclo de vida**

| Instante | De | Para | Ator | Detalhe |
|---|---|---|---|---|
| 2026-11-27 02:41 | — | ABERTO | rpa | anomalia detectada: estado atencao |
| 2026-11-27 02:41 | ABERTO | EM_TRATAMENTO | rpa | recomendação técnica registrada |
| 2026-11-27 02:51 | EM_TRATAMENTO | EM_TRATAMENTO | rpa | 1 nova(s) recomendação(ões) registrada(s) |
| 2026-11-27 03:01 | EM_TRATAMENTO | EM_TRATAMENTO | rpa | 1 nova(s) recomendação(ões) registrada(s) |

## Estado final dos motores

| Motor | Estado | Atualizado em |
|---|---|---|
| MTR-001 | saudavel | 2026-11-27 03:06 |
| MTR-002 | manutencao | 2026-11-27 03:06 |
| MTR-003 | atencao | 2026-11-27 03:06 |
| MTR-004 | critico | 2026-11-27 03:06 |

## Leituras em quarentena

| Motivo | Linha bruta |
|---|---|
| — | — |
