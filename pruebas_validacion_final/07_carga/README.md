# Prueba de carga

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

## Escenario

Varios alumnos simulados conversan con el sistema a la vez. En cada nivel de concurrencia (1, 2, 4 y 8 alumnos en paralelo) cada alumno abre su consulta y envía 5 preguntas; se repite tres veces y se mide latencia, caudal y errores.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | Carga (rendimiento bajo concurrencia) |
| Herramienta | Python con httpx y asyncio |
| Servidor | Uvicorn local en el puerto 3100, sesiones en memoria y modelo sustituido por reglas (`local-development`), para medir solo el costo del sistema |
| Equipo | Windows 11, Intel de 20 núcleos lógicos, Python 3.14.4 |
| Parámetros | Concurrencias 1, 2, 4 y 8 · 5 turnos por alumno · 3 repeticiones |
| Fecha de la corrida | 09/12/2026, 22:13 |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
cd pruebas/38_ta024_metricas/codigo
../../../backend/.venv/Scripts/python.exe 02_carga_concurrente.py --base-url http://127.0.0.1:3100 --concurrencias 1 2 4 8 --turnos 5 --pausa-rondas 5 --etiqueta validacion_final_r1
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Turnos enviados | 225 (3 repeticiones × 75) |
| Turnos exitosos | 225 (100 %) |
| Errores | 0 |

| Concurrencia | Turnos OK | Latencia p50 (ms) | Latencia p95 (ms) | Turnos por minuto |
|---:|---:|---:|---:|---:|
| 1 | 15/15 | 42.8–44.5 | 44.7–59.8 | 1014–1146 |
| 2 | 30/30 | 94.8–97.2 | 98.3–105 | 1160–1193 |
| 4 | 60/60 | 165.6–177.1 | 192.7–205.9 | 1267–1344 |
| 8 | 120/120 | 351.2–385.8 | 433.6–496.5 | 1148–1263 |

*Rangos entre las tres repeticiones.*

> **Nota:** El informe PDF de esta carpeta describe la corrida del 2 de diciembre, cuyos archivos de salida no están en el repositorio. Los archivos de `resultados/` son de una nueva corrida con los mismos parámetros, del 9 de diciembre, que dio el mismo resultado: 225/225 turnos exitosos y 0 errores.

### Archivos de resultado

| Archivo | Origen en el repositorio |
|:--|:--|
| [`carga_meta_validacion_final_r1.json`](resultados/carga_meta_validacion_final_r1.json) | `pruebas/38_ta024_metricas/resultados/carga_meta_validacion_final_r1.json` |
| [`carga_peticiones_validacion_final_r1.csv`](resultados/carga_peticiones_validacion_final_r1.csv) | `pruebas/38_ta024_metricas/resultados/carga_peticiones_validacion_final_r1.csv` |
| [`carga_resumen_validacion_final_r1.csv`](resultados/carga_resumen_validacion_final_r1.csv) | `pruebas/38_ta024_metricas/resultados/carga_resumen_validacion_final_r1.csv` |
| [`carga_meta_validacion_final_r2.json`](resultados/carga_meta_validacion_final_r2.json) | `pruebas/38_ta024_metricas/resultados/carga_meta_validacion_final_r2.json` |
| [`carga_peticiones_validacion_final_r2.csv`](resultados/carga_peticiones_validacion_final_r2.csv) | `pruebas/38_ta024_metricas/resultados/carga_peticiones_validacion_final_r2.csv` |
| [`carga_resumen_validacion_final_r2.csv`](resultados/carga_resumen_validacion_final_r2.csv) | `pruebas/38_ta024_metricas/resultados/carga_resumen_validacion_final_r2.csv` |
| [`carga_meta_validacion_final_r3.json`](resultados/carga_meta_validacion_final_r3.json) | `pruebas/38_ta024_metricas/resultados/carga_meta_validacion_final_r3.json` |
| [`carga_peticiones_validacion_final_r3.csv`](resultados/carga_peticiones_validacion_final_r3.csv) | `pruebas/38_ta024_metricas/resultados/carga_peticiones_validacion_final_r3.csv` |
| [`carga_resumen_validacion_final_r3.csv`](resultados/carga_resumen_validacion_final_r3.csv) | `pruebas/38_ta024_metricas/resultados/carga_resumen_validacion_final_r3.csv` |
| [`carga_consola_validacion_final.txt`](resultados/carga_consola_validacion_final.txt) | `pruebas/38_ta024_metricas/resultados/carga_consola_validacion_final.txt` |

## Código de prueba

- [`codigo/02_carga_concurrente.py`](codigo/02_carga_concurrente.py)
- [`codigo/comun.py`](codigo/comun.py)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](07_Prueba_carga_Validacion_final.pdf)

## Alcance

Medición local sin el modelo de lenguaje; no incluye el tiempo de respuesta de Groq ni representa la capacidad del despliegue en Render.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
