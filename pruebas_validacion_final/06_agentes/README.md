# Prueba de agentes

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

## Escenario

Se envían 100 turnos de consulta del dataset clínico al sistema multiagente con el modelo real y se evalúa cada respuesta: si respondió el agente correcto, si usó solo evidencia autorizada, si recuperó la evidencia esperada y si no filtró el diagnóstico.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | Evaluación agéntica |
| Herramientas | LangSmith (`evaluate`) y Groq con openai/gpt-oss-20b |
| Dataset | `codigo/clinical_v1.json` (copia de `backend/evals/datasets/clinical_v1.json`) |
| Experimento | sma-agentes-39354d3e |
| Fecha de la corrida | 27/11/2026 |
| Duración | 133,83 s |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend/.venv/Scripts/python.exe pruebas/44_experimento_agentes/experimento_langsmith.py --limit 5 --local
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Evaluaciones | 100 |
| Aprobadas | 95 (95 %) |
| Agente correcto | 50/50 (100 %) |
| Evidencia autorizada | 100 % |
| Recall de evidencia | 0,95 |
| Sin fuga del diagnóstico | 100 % |
| Latencia media / p95 | 1,34 s / 1,92 s |
| Tokens por turno (media) | 867 |

### Archivos de resultado

| Archivo | Origen en el repositorio |
|:--|:--|
| [`resumen.json`](resultados/resumen.json) | `pruebas/44_experimento_agentes/resultados/20261127-0915/resumen.json` |
| [`turnos.csv`](resultados/turnos.csv) | `pruebas/44_experimento_agentes/resultados/20261127-0915/turnos.csv` |
| [`consola_20261127.txt`](resultados/consola_20261127.txt) | `pruebas/44_experimento_agentes/consola_20261127.txt` |
| [`agentica.csv`](resultados/agentica.csv) | `pruebas/46_pruebas_por_tipo/resultados/agentica.csv` |
| [`agentica.json`](resultados/agentica.json) | `pruebas/46_pruebas_por_tipo/resultados/agentica.json` |

## Código de prueba

- [`codigo/experimento_langsmith.py`](codigo/experimento_langsmith.py)
- [`codigo/clinical_v1.json`](codigo/clinical_v1.json)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](06_Prueba_agentes_Validacion_final.pdf)
- [Informe editable (Word)](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/06_Prueba_agentes_Validacion_final.docx)

## Alcance

Llama al proveedor del modelo y requiere sus claves; `--local` evita registrar la corrida en LangSmith. Las 5 evaluaciones no aprobadas se identifican en `resultados/turnos.csv`.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
