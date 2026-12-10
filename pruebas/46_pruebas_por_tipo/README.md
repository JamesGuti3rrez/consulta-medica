# Pruebas por tipo

## Escenario

Corre las suites del proyecto agrupadas por tipo de prueba (unitarias, integración, funcionales, RAG) y consolida en una sola tabla también los resultados de caja negra, E2E y agentes.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramientas | pytest 8.3.4, node --test, Playwright y LangSmith |
| Fecha de la consolidación | 27/11/2026 |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend/.venv/Scripts/python.exe pruebas/46_pruebas_por_tipo/correr_por_tipo.py unitarias
backend/.venv/Scripts/python.exe pruebas/46_pruebas_por_tipo/consolidar.py
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Unitarias | 429/429 |
| Integración | 216/216 |
| Funcionales | 325/325 |
| Caja negra | 41/42 |
| E2E | 28/28 |
| Agentes | 95/100 |
| RAG | 155/155 |

## Archivos

- [`correr_por_tipo.py`](correr_por_tipo.py): ejecuta las suites de un tipo
- [`consolidar.py`](consolidar.py): arma la tabla consolidada
- [`resultados/resumen_por_tipo.csv`](resultados/resumen_por_tipo.csv): tabla consolidada
- [`resultados/`](resultados/): salidas por tipo (CSV, JSON, JUnit y consola)

Cada tipo tiene su ficha en [`pruebas_validacion_final/`](../../pruebas_validacion_final/README.md).
