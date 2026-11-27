# Evidência de execução ponta a ponta

Gerado automaticamente a partir do banco SQLite. Cadeia comprovada por evento: **alerta detectado → status atualizado → recomendação técnica registrada**.

## Execuções (ciclos)

| Ciclo | Instante dos dados | Lidas | Gravadas | Duplicadas | Quarentena | Eventos abertos | Resolvidos | Falhas |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-11-25 08:00 | 5 | 4 | 1 | 0 | 0 | 0 | 0 |
| 2 | 2026-11-25 08:10 | 4 | 4 | 0 | 0 | 1 | 0 | 0 |
| 3 | 2026-11-25 08:20 | 4 | 4 | 0 | 0 | 1 | 0 | 0 |
| 4 | 2026-11-25 08:30 | 4 | 3 | 0 | 1 | 0 | 0 | 0 |
| 5 | 2026-11-25 08:40 | 5 | 4 | 0 | 1 | 0 | 0 | 0 |
| 6 | 2026-11-25 08:50 | 4 | 3 | 0 | 1 | 0 | 0 | 0 |
| 7 | 2026-11-25 09:00 | 4 | 4 | 0 | 0 | 0 | 1 | 0 |
| 8 | 2026-11-25 09:10 | 4 | 4 | 0 | 0 | 1 | 0 | 0 |

## Eventos

### Evento 1 — MTR-004 (ENCAMINHADO)

- Aberto em 2026-11-25 08:10; severidade máxima: **critico**
- Resolução: criticidade persistente: encaminhado à equipe de manutenção

**1. Alerta detectado e status atualizado**

| Instante | De | Para | Motivo |
|---|---|---|---|
| 2026-11-25 08:10 | saudavel | atencao | temp_c=85 (>= 75, atencao); vibracao_mms=5.2 (>= 4.5, atencao) |
| 2026-11-25 08:20 | atencao | critico | temp_c=92 (>= 90, critico); vibracao_mms=7.3 (>= 7.1, critico); corrente_a=52 (>= 51, critico) |

**2. Recomendação técnica registrada**

| Grandeza | Nível | Valor | Procedimento | Prazo | Fonte |
|---|---|---|---|---|---|
| temp_c | atencao | 85 | Monitorar temperatura de perto e checar ventilacao nas proximas horas. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| vibracao_mms | atencao | 5.2 | Agendar inspecao preventiva de rolamentos. Tendencia de vibracao em elevacao. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| temp_c | critico | 92 | Reduzir carga imediatamente e inspecionar sistema de ventilacao/refrigeracao. Risco de dano ao isolamento. | em ate 24h | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| vibracao_mms | critico | 7.3 | Parar o motor e inspecionar rolamentos e alinhamento do eixo. Vibracao em nivel de falha iminente. | em ate 24h | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| corrente_a | critico | 52 | Verificar sobrecarga mecanica e conexoes eletricas. Corrente acima do limite de projeto. | em ate 24h | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |

**3. Trilha do ciclo de vida**

| Instante | De | Para | Ator | Detalhe |
|---|---|---|---|---|
| 2026-11-25 08:10 | — | ABERTO | rpa | anomalia detectada: estado atencao |
| 2026-11-25 08:10 | ABERTO | EM_TRATAMENTO | rpa | recomendação técnica registrada |
| 2026-11-25 08:20 | EM_TRATAMENTO | EM_TRATAMENTO | rpa | severidade subiu de atencao para critico |
| 2026-11-25 08:20 | EM_TRATAMENTO | EM_TRATAMENTO | rpa | 3 nova(s) recomendação(ões) registrada(s) |
| 2026-11-25 08:30 | EM_TRATAMENTO | ENCAMINHADO | rpa | crítico por 2 ciclos seguidos; aguardando atuação humana |

### Evento 2 — MTR-003 (RESOLVIDO)

- Aberto em 2026-11-25 08:20; severidade máxima: **atencao**; fechado em 2026-11-25 09:00
- Resolução: estado saudável por 2 ciclos seguidos

**1. Alerta detectado e status atualizado**

| Instante | De | Para | Motivo |
|---|---|---|---|
| 2026-11-25 08:20 | saudavel | atencao | temp_c=76 (>= 75, atencao) |
| 2026-11-25 08:50 | atencao | saudavel | todas as grandezas dentro dos limites |

**2. Recomendação técnica registrada**

| Grandeza | Nível | Valor | Procedimento | Prazo | Fonte |
|---|---|---|---|---|---|
| temp_c | atencao | 76 | Monitorar temperatura de perto e checar ventilacao nas proximas horas. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |
| corrente_a | atencao | 47 | Acompanhar consumo de corrente; avaliar condicao de carga do equipamento. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |

**3. Trilha do ciclo de vida**

| Instante | De | Para | Ator | Detalhe |
|---|---|---|---|---|
| 2026-11-25 08:20 | — | ABERTO | rpa | anomalia detectada: estado atencao |
| 2026-11-25 08:20 | ABERTO | EM_TRATAMENTO | rpa | recomendação técnica registrada |
| 2026-11-25 08:30 | EM_TRATAMENTO | EM_TRATAMENTO | rpa | 1 nova(s) recomendação(ões) registrada(s) |
| 2026-11-25 09:00 | EM_TRATAMENTO | RESOLVIDO | rpa | saudável por 2 ciclos seguidos |

### Evento 3 — MTR-001 (EM_TRATAMENTO)

- Aberto em 2026-11-25 09:10; severidade máxima: **atencao**
- Resolução: em andamento

**1. Alerta detectado e status atualizado**

| Instante | De | Para | Motivo |
|---|---|---|---|
| 2026-11-25 09:10 | saudavel | atencao | vibracao_mms=4.8 (>= 4.5, atencao) |

**2. Recomendação técnica registrada**

| Grandeza | Nível | Valor | Procedimento | Prazo | Fonte |
|---|---|---|---|---|---|
| vibracao_mms | atencao | 4.8 | Agendar inspecao preventiva de rolamentos. Tendencia de vibracao em elevacao. | nos proximos dias | Forzy Sprint 3 - nlp_summary.py (recomendações e prazos) |

**3. Trilha do ciclo de vida**

| Instante | De | Para | Ator | Detalhe |
|---|---|---|---|---|
| 2026-11-25 09:10 | — | ABERTO | rpa | anomalia detectada: estado atencao |
| 2026-11-25 09:10 | ABERTO | EM_TRATAMENTO | rpa | recomendação técnica registrada |

## Estado final dos motores

| Motor | Estado | Atualizado em |
|---|---|---|
| MTR-001 | atencao | 2026-11-25 09:10 |
| MTR-002 | manutencao | 2026-11-25 09:10 |
| MTR-003 | saudavel | 2026-11-25 09:10 |
| MTR-004 | critico | 2026-11-25 09:10 |

## Leituras em quarentena

| Motivo | Linha bruta |
|---|---|
| temp_c não numérico: 'ERR' | `{"timestamp": "2026-11-25 08:30", "tag": "MTR-001", "temp_c": "ERR", "vibracao_mms": "2.1", "corrente_a": "38", "tensao_v": "382", "rotacao_rpm": "1760"}` |
| motor desconhecido: 'MTR-999' | `{"timestamp": "2026-11-25 08:40", "tag": "MTR-999", "temp_c": "60", "vibracao_mms": "2.0", "corrente_a": "38", "tensao_v": "380", "rotacao_rpm": "1760"}` |
| vibracao_mms ausente | `{"timestamp": "2026-11-25 08:50", "tag": "MTR-002", "temp_c": "28", "vibracao_mms": "", "corrente_a": "0", "tensao_v": "380", "rotacao_rpm": "0"}` |
