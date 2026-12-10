# Prueba de integración

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

## Escenario

Se comprueba que las piezas trabajan juntas: rutas de la API, servicios, grupos y almacenamiento, usando TestClient y almacenes de prueba para no tocar la base productiva.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | Integración |
| Herramienta | pytest 8.3.4 con TestClient de FastAPI |
| Suites | `backend/tests/integration` y `backend/tests/groups` |
| Entorno | Local, con almacenes simulados |
| Fecha de la corrida | 27/11/2026 |
| Duración | 62,65 s |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend/.venv/Scripts/python.exe pruebas/46_pruebas_por_tipo/correr_por_tipo.py integracion
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Pruebas ejecutadas | 216 |
| Aprobadas | 216 (100 %) |
| Fallidas | 0 |

### Archivos de resultado

| Archivo | Origen en el repositorio |
|:--|:--|
| [`integracion.csv`](resultados/integracion.csv) | `pruebas/46_pruebas_por_tipo/resultados/integracion.csv` |
| [`integracion.json`](resultados/integracion.json) | `pruebas/46_pruebas_por_tipo/resultados/integracion.json` |
| [`integracion_junit.xml`](resultados/integracion_junit.xml) | `pruebas/46_pruebas_por_tipo/resultados/integracion_junit.xml` |
| [`integracion_pytest.txt`](resultados/integracion_pytest.txt) | `pruebas/46_pruebas_por_tipo/resultados/integracion_pytest.txt` |
| [`resumen_por_tipo.csv`](resultados/resumen_por_tipo.csv) | `pruebas/46_pruebas_por_tipo/resultados/resumen_por_tipo.csv` |

## Código de prueba

- [`codigo/correr_por_tipo.py`](codigo/correr_por_tipo.py)
- [`codigo/backend_tests/integration/`](codigo/backend_tests/integration/)
- [`codigo/backend_tests/groups/`](codigo/backend_tests/groups/)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](05_Prueba_integracion_Validacion_final.pdf)
- [Informe editable (Word)](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/05_Prueba_integracion_Validacion_final.docx)

## Alcance

Usa dependencias de prueba y almacenes simulados; no prueba la base productiva.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
