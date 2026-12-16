# Cobertura del backend (caja blanca)

## Escenario

Se ejecutan todas las suites del backend midiendo qué líneas del código se recorren.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramienta | pytest 8.3.4 con pytest-cov |
| Fecha de la corrida | 09/12/2026 |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
npm install                              # PGlite para tests/groups
npm run setup -- --extras dev,evals      # entorno Python nuevo con pytest-cov y RAGAS
npm run test:coverage
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Pruebas | 901 aprobadas, 6 omitidas, 0 fallidas |
| Cobertura de líneas | 82,4 % (4 951 de 6 007 sentencias) |

## Archivos

- [`correr_cobertura.py`](correr_cobertura.py): ejecutor de la cobertura
- [`matriz_modulos.py`](matriz_modulos.py): genera la matriz por módulo
- [`resultados/20261209_164541/`](resultados/20261209_164541/): salida de la corrida del 9/12 (JSON, JUnit, CSV, gráfico y consola)
- [`ejecucion_20261125.txt`](ejecucion_20261125.txt): corrida anterior, del 25/11, como referencia

Ficha completa con escenario, datos y salidas: [`pruebas_validacion_final/04_caja_blanca`](../../pruebas_validacion_final/04_caja_blanca/README.md).
