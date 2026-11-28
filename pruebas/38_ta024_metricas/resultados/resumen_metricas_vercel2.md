# TA-024 · Resumen de métricas (vercel2)

Generado 2026-11-25T17:23:56-05:00 por graficar.py.

## Latencia por turno (https://consulta-medica-three.vercel.app)

Fecha 2026-11-25T16:27:46-05:00. LLM `groq-pool`, recuperación `supabase-case-evidence`, sesiones `supabase`. Turnos OK 191 de 200; errores {'503': 9}.

| Medición (ms) | n | Media | DE | p50 | p90 | p95 | p99 | Máx. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Inicio de consulta | 20 | 422 | 80 | 403 | 457 | 491 | 685 | 734 |
| Turno (todos) | 191 | 1 413 | 1 602 | 1 200 | 1 899 | 2 100 | 4 829 | 21 760 |
| Turno (sin el primero, en caliente) | 190 | 1 410 | 1 606 | 1 199 | 1 859 | 2 104 | 4 835 | 21 760 |
| Turno · Laboratorio | 14 | 783 | 123 | 752 | 873 | 990 | 1 119 | 1 152 |
| Turno · Médico asistente | 98 | 1 142 | 435 | 1 137 | 1 497 | 1 688 | 2 030 | 4 126 |
| Turno · Paciente | 73 | 1 953 | 2 451 | 1 596 | 2 194 | 2 669 | 9 971 | 21 760 |
| Turno · Radiología | 6 | 732 | 54 | 724 | 783 | 809 | 830 | 835 |

## Voz neuronal (edge-tts por /api/voz)

Arranque en frío (primera frase): primer trozo 595.3 ms, total 686.2 ms.

| Medición (ms) | n | Media | p50 | p90 | p95 | p99 | Máx. |
|---|---:|---:|---:|---:|---:|---:|---:|
| Primer trozo | 47 | 367 | 363 | 408 | 416 | 425 | 431 |
| Audio completo | 47 | 503 | 488 | 585 | 611 | 672 | 698 |

## Carga concurrente (throughput)

| Alumnos simultáneos | Turnos OK / enviados | Duración (s) | Turnos/min | p50 (ms) | p95 (ms) | Error % [IC95] | Status |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4/5 | 6.07 | 39.51 | 1 063 | 1 998 | 20.0 [3.6–62.4] | {"200": 4, "503": 1} |
| 2 | 10/10 | 9.58 | 62.61 | 1 380 | 1 589 | 0.0 [0.0–27.8] | {"200": 10} |
| 4 | 19/20 | 9.16 | 124.48 | 1 226 | 1 883 | 5.0 [0.9–23.6] | {"200": 19, "503": 1} |
| 8 | 18/40 | 8.52 | 126.79 | 945 | 1 642 | 55.0 [39.8–69.3] | {"200": 18, "503": 22} |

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

- `graficos/G01_latencia_turno_distribucion_vercel2.png`
- `graficos/G02_latencia_por_agente_vercel2.png`
- `graficos/G03_latencia_por_escenario_vercel2.png`
- `graficos/G04_latencia_secuencia_vercel2.png`
- `graficos/G07_voz_primer_trozo_vercel2.png`
- `graficos/G05_percentiles_por_operacion_vercel2.png`
- `graficos/G06_carga_concurrente_vercel2.png`
- `graficos/G08_rag_metricas_globales.png`
- `graficos/G09_rag_por_especialidad.png`
