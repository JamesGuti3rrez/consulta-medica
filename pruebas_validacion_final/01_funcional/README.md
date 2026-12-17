# Prueba funcional

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

> **Casos del Excel ejecutados con Selenium y el modelo real (17/12/2026):** 28 casos y 125 pasos: 20 PASE, 6 OBSERVADO y 2 FALLA (3.2, calificación automática no implementada; 3.4, falta la tabla `intentos` en Supabase). Detalle en [`ejecucion_excel_20261217/`](ejecucion_excel_20261217/README.md) y Excel ejecutado en [`03_Plan_de_Pruebas_ejecutado_20261217.xlsx`](03_Plan_de_Pruebas_ejecutado_20261217.xlsx).

## Escenario

Un estudiante recorre consultas completas en los 43 casos curados: pregunta al paciente, pide exámenes, registra hipótesis y cierra con el diagnóstico. Se comprueba que cada historia de usuario cumple su criterio de aceptación: el agente correcto responde, solo se revela la evidencia autorizada, las contraindicaciones generan alerta y la evaluación final es determinista.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | Funcional (criterios de aceptación de las historias de usuario) |
| Herramienta | pytest 8.3.4 (Python 3.12, entorno `backend/.venv`) |
| Suites | `backend/tests/sprint2`, `backend/tests/security`, recorrido de los 43 casos, contraindicaciones y determinismo |
| Entorno | Local, con almacenes de prueba (sin base productiva) |
| Fecha de la corrida | 27/11/2026 |
| Duración | 1 084,65 s |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend/.venv/Scripts/python.exe pruebas/46_pruebas_por_tipo/correr_por_tipo.py funcionales
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Pruebas ejecutadas | 325 |
| Aprobadas | 325 (100 %) |
| Fallidas | 0 |

### Archivos de resultado

| Archivo | Origen en el repositorio |
|:--|:--|
| [`funcionales.csv`](resultados/funcionales.csv) | `pruebas/46_pruebas_por_tipo/resultados/funcionales.csv` |
| [`funcionales.json`](resultados/funcionales.json) | `pruebas/46_pruebas_por_tipo/resultados/funcionales.json` |
| [`funcionales_junit.xml`](resultados/funcionales_junit.xml) | `pruebas/46_pruebas_por_tipo/resultados/funcionales_junit.xml` |
| [`funcionales_pytest.txt`](resultados/funcionales_pytest.txt) | `pruebas/46_pruebas_por_tipo/resultados/funcionales_pytest.txt` |
| [`resumen_por_tipo.csv`](resultados/resumen_por_tipo.csv) | `pruebas/46_pruebas_por_tipo/resultados/resumen_por_tipo.csv` |
| [`contraindicaciones.json`](resultados/contraindicaciones.json) | `pruebas/39_indicadores_charter/resultados/contraindicaciones.json` |
| [`determinismo.json`](resultados/determinismo.json) | `pruebas/45_determinismo/resultados/determinismo.json` |

## Código de prueba

- [`codigo/correr_por_tipo.py`](codigo/correr_por_tipo.py)
- [`codigo/consolidar.py`](codigo/consolidar.py)
- [`codigo/medir_contraindicaciones.py`](codigo/medir_contraindicaciones.py)
- [`codigo/medir_determinismo.py`](codigo/medir_determinismo.py)
- [`codigo/backend_tests/sprint2/`](codigo/backend_tests/sprint2/)
- [`codigo/backend_tests/security/`](codigo/backend_tests/security/)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](01_Prueba_funcional_Validacion_final.pdf)
- [Informe editable (Word)](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/01_Prueba_funcional_Validacion_final.docx)

## Alcance

El resultado corresponde a esa corrida; no es una validación clínica hecha por profesionales.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
