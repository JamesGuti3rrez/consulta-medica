# Experimento de agentes

## Escenario

Se envían 100 turnos del dataset clínico al sistema multiagente con el modelo real y se evalúa cada respuesta con LangSmith.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramientas | LangSmith y Groq (openai/gpt-oss-20b) |
| Fecha de la corrida | 27/11/2026 |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend/.venv/Scripts/python.exe pruebas/44_experimento_agentes/experimento_langsmith.py --limit 5 --local
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Evaluaciones | 95/100 aprobadas |
| Agente correcto | 50/50 |
| Sin fuga del diagnóstico | 100 % |

## Archivos

- [`experimento_langsmith.py`](experimento_langsmith.py): código de la prueba
- [`resultados/20261127-0915/`](resultados/20261127-0915/): resumen y turnos de la corrida
- [`consola_20261127.txt`](consola_20261127.txt): consola de la corrida

Ficha completa: [`pruebas_validacion_final/06_agentes`](../../pruebas_validacion_final/06_agentes/README.md).
