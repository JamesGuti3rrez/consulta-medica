# Prueba unitaria

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

## Escenario

Cada función y regla se prueba de forma aislada, sin levantar el recorrido completo: transformación y validación de casos, catálogo, reglas de negocio, servicios con persistencia simulada y las funciones de voz y labios del frontend.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | Unitaria |
| Herramientas | pytest 8.3.4 y `node --test` |
| Suites | `backend/tests/unit` y pruebas seleccionadas de `backend/tests`; `frontend/tests/labios.test.mjs` |
| Entorno | Local |
| Fecha de la corrida | 16/12/2026, 16:18–16:21 (hora de Perú), commit `aa4d695` |
| Ejecutada por | Rodrigo Nicolás Flores Álvarez, en Windows 10 Pro (i5-10400, 23,8 GB de RAM), Python 3.13.7, Node 22.19.0 |
| Duración | 20,41 s |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend/.venv/Scripts/python.exe pruebas/46_pruebas_por_tipo/correr_por_tipo.py unitarias
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Pruebas ejecutadas | 504 (492 de pytest y 12 de `node --test`) |
| Aprobadas | 504 (100 %) |
| Fallidas | 0 |

### Archivos de resultado

Corrida oficial del 16/12/2026 (commit `aa4d695`), en [`resultados/20261216/`](resultados/20261216/). 

| Archivo | Contenido |
|:--|:--|
| [`unitarias.csv`](resultados/20261216/unitarias.csv) | Una fila por prueba: módulo, resultado y duración |
| [`unitarias.json`](resultados/20261216/unitarias.json) | Lo mismo en JSON |
| [`unitarias_junit.xml`](resultados/20261216/unitarias_junit.xml) | Salida JUnit de pytest |
| [`unitarias_pytest.txt`](resultados/20261216/unitarias_pytest.txt) | Salida de consola de pytest |
| [`consola_por_tipo.txt`](resultados/20261216/consola_por_tipo.txt) | Resumen del ejecutor por tipo |
| [`ejecucion.txt`](resultados/20261216/ejecucion.txt) | Fecha, ejecutor, commit y equipo |

Los archivos sueltos en `resultados/` son de la corrida anterior y se conservan como antecedente.

## Código de prueba

- [`codigo/correr_por_tipo.py`](codigo/correr_por_tipo.py)
- [`codigo/backend_tests/unit/`](codigo/backend_tests/unit/)
- [`codigo/backend_tests/test_ampliacion_casos.py/`](codigo/backend_tests/test_ampliacion_casos.py/)
- [`codigo/backend_tests/test_case_catalog_api.py/`](codigo/backend_tests/test_case_catalog_api.py/)
- [`codigo/backend_tests/test_case_rules.py/`](codigo/backend_tests/test_case_rules.py/)
- [`codigo/backend_tests/test_case_transform.py/`](codigo/backend_tests/test_case_transform.py/)
- [`codigo/backend_tests/test_familias_sinteticas.py/`](codigo/backend_tests/test_familias_sinteticas.py/)
- [`codigo/backend_tests/test_medqa_adapter.py/`](codigo/backend_tests/test_medqa_adapter.py/)
- [`codigo/backend_tests/test_quality_gates.py/`](codigo/backend_tests/test_quality_gates.py/)
- [`codigo/backend_tests/test_sources_fetch.py/`](codigo/backend_tests/test_sources_fetch.py/)
- [`codigo/frontend_tests/labios.test.mjs/`](codigo/frontend_tests/labios.test.mjs/)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](02_Prueba_unitaria_Validacion_final.pdf)
- [Informe editable (Word)](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/02_Prueba_unitaria_Validacion_final.docx)

## Alcance

El total y la duración describen esa ejecución concreta; para certificar otro commit hay que volver a correr la suite.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
