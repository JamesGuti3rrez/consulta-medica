# TA-024 · Resumen de métricas (vercel)

Generado 2026-11-25T17:23:47-05:00 por graficar.py.

## Latencia por turno (https://consulta-medica-three.vercel.app)

Fecha 2026-11-24T11:03:03-05:00. LLM `groq-pool`, recuperación `supabase-case-evidence`, sesiones `supabase`. Turnos OK 183 de 200; errores {'503': 17}.

| Medición (ms) | n | Media | DE | p50 | p90 | p95 | p99 | Máx. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Inicio de consulta | 20 | 432 | 103 | 397 | 535 | 620 | 742 | 773 |
| Turno (todos) | 183 | 1 422 | 748 | 1 286 | 2 066 | 2 302 | 4 895 | 6 476 |
| Turno (sin el primero, en caliente) | 182 | 1 419 | 749 | 1 286 | 2 067 | 2 303 | 4 908 | 6 476 |
| Turno · Laboratorio | 14 | 761 | 89 | 741 | 892 | 930 | 948 | 952 |
| Turno · Médico asistente | 95 | 1 193 | 585 | 1 166 | 1 474 | 1 670 | 2 494 | 5 959 |
| Turno · Paciente | 68 | 1 928 | 758 | 1 842 | 2 345 | 2 499 | 5 260 | 6 476 |
| Turno · Radiología | 6 | 847 | 350 | 725 | 1 179 | 1 362 | 1 508 | 1 544 |

## Voz neuronal (edge-tts por /api/voz)

Arranque en frío (primera frase): primer trozo 573.6 ms, total 686.9 ms.

| Medición (ms) | n | Media | p50 | p90 | p95 | p99 | Máx. |
|---|---:|---:|---:|---:|---:|---:|---:|
| Primer trozo | 47 | 392 | 382 | 459 | 481 | 503 | 504 |
| Audio completo | 47 | 551 | 534 | 667 | 693 | 775 | 827 |

## Carga concurrente (throughput)

| Alumnos simultáneos | Turnos OK / enviados | Duración (s) | Turnos/min | p50 (ms) | p95 (ms) | Error % [IC95] | Status |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4/5 | 6.85 | 35.02 | 1 261 | 1 916 | 20.0 [3.6–62.4] | {"200": 4, "503": 1} |
| 2 | 10/10 | 8.8 | 68.19 | 1 360 | 1 834 | 0.0 [0.0–27.8] | {"200": 10} |
| 4 | 18/20 | 7.99 | 135.11 | 1 478 | 2 104 | 10.0 [2.8–30.1] | {"200": 18, "503": 2} |
| 8 | 29/40 | 9.64 | 180.57 | 899 | 2 055 | 27.5 [16.1–42.8] | {"200": 29, "503": 11} |

## Recuperación de evidencia (RAG, TA-023)

Corrida `remoto_20261124_completo`, recuperador `SupabasePgvectorRetriever`, estado `ok`, 100 consultas.

| Especialidad | k | Consultas | P@k (con ref.) | Recall@k | Hit@k | Abstención | Fallos seguridad | RAGAS ctx P | RAGAS ctx R | Faithfulness | Relevancy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ALL | 3 | 100 | 0.460 | 0.950 | 1.000 | 1.000 | 0 | 1.000 | 0.950 | N/A | N/A |
| ALL | 5 | 100 | 0.312 | 0.978 | 1.000 | 1.000 | 0 | 1.000 | 0.978 | N/A | N/A |
| cirugia_general | 3 | 20 | 0.467 | 0.938 | 1.000 | 1.000 | 0 | 1.000 | 0.938 | N/A | N/A |
| cirugia_general | 5 | 20 | 0.320 | 0.963 | 1.000 | 1.000 | 0 | 1.000 | 0.963 | N/A | N/A |
| emergencias | 3 | 20 | 0.367 | 1.000 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | N/A | N/A |
| emergencias | 5 | 20 | 0.220 | 1.000 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | N/A | N/A |
| ginecologia_obstetricia | 3 | 20 | 0.500 | 0.975 | 1.000 | 1.000 | 0 | 1.000 | 0.975 | N/A | N/A |
| ginecologia_obstetricia | 5 | 20 | 0.320 | 1.000 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | N/A | N/A |
| medicina_interna | 3 | 20 | 0.500 | 0.897 | 1.000 | 1.000 | 0 | 1.000 | 0.897 | N/A | N/A |
| medicina_interna | 5 | 20 | 0.380 | 0.963 | 1.000 | 1.000 | 0 | 1.000 | 0.963 | N/A | N/A |
| pediatria | 3 | 20 | 0.467 | 0.938 | 1.000 | 1.000 | 0 | 1.000 | 0.938 | N/A | N/A |
| pediatria | 5 | 20 | 0.320 | 0.963 | 1.000 | 1.000 | 0 | 1.000 | 0.963 | N/A | N/A |

Hit@3 global = 1.000 (n = 50; IC 95 % Wilson 0.929–1.000).  
Hit@5 global = 1.000 (n = 50; IC 95 % Wilson 0.929–1.000).  

## Gráficos

- `graficos/G01_latencia_turno_distribucion_vercel.png`
- `graficos/G02_latencia_por_agente_vercel.png`
- `graficos/G03_latencia_por_escenario_vercel.png`
- `graficos/G04_latencia_secuencia_vercel.png`
- `graficos/G07_voz_primer_trozo_vercel.png`
- `graficos/G05_percentiles_por_operacion_vercel.png`
- `graficos/G06_carga_concurrente_vercel.png`
- `graficos/G08_rag_metricas_globales.png`
- `graficos/G09_rag_por_especialidad.png`
