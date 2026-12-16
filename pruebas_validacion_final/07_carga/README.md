# Prueba de carga

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

> **Herramienta de la prueba de carga: Locust.** La corrida oficial es la del 16/12/2026 con Locust contra el backend local con Groq; ver [Prueba de carga con Locust (16/12/2026)](#prueba-de-carga-con-locust-16122026). Lo que sigue en las secciones «Escenario», «Datos técnicos» y «Salidas» es la medición previa con el arnés propio TA-024 (sin modelo), que se conserva como referencia del costo del sistema sin el LLM.

## Escenario (arnés TA-024, 09/12/2026)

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
| [`consolidado.json`](resultados/consolidado.json) | Generado el 16/12/2026 desde los tres `carga_resumen_*` con [`codigo/consolidar_resultados.py`](codigo/consolidar_resultados.py) |
| [`terminal_carga.png`](resultados/terminal_carga.png) | Generado el 16/12/2026: la consola anterior renderizada como imagen (no es una captura de pantalla de la corrida) |

## Prueba de carga con Locust (16/12/2026)

### Por qué Locust

Se eligió Locust (y no JMeter) porque está escrito en Python, el mismo lenguaje del backend: el escenario es código versionado ([`locust/locustfile.py`](locust/locustfile.py)), se instala con pip en el mismo entorno virtual, maneja sin esfuerzo la credencial de invitado (`X-Session-Token`) que devuelve cada consulta y deja en CSV y HTML las métricas estándar (percentiles, RPS, fallos por causa) sin plantillas XML.

### Escenario

Cada usuario virtual es un **estudiante invitado** que hace una consulta completa, igual que en el navegador, y luego empieza otra:

| Paso | Petición (nombre en las estadísticas) | Qué hace |
|:--|:--|:--|
| 1 | `GET /api/caso` | Recibe un caso al azar del catálogo local (43 casos), como la portada |
| 2 | `POST /api/ai/sessions` | Abre la consulta de invitado con ese `case_id`; recibe `session_id` y `session_token` |
| 3 | `POST /api/ai/sessions/[id]/message` ×6 | Turnos de chat en español: motivo de consulta, evolución, antecedentes, exploración física y signos vitales, hemograma y bioquímica, radiografía o ecografía (dos variantes por paso, elegidas al azar). Cada turno pasa por el orquestador y, cuando el agente lo necesita, por Groq |
| 4 | `GET /api/ai/sessions/[id]/events` ×2 | Bitácora de la consulta, a mitad y al final |
| 5 | `POST /api/ai/sessions/[id]/finish` | Registra un diagnóstico provisional con `confirmado: true` y cierra |

Entre turnos hay un «tiempo de pensar» aleatorio de 3 a 6 s. Las rutas se agrupan por plantilla (`[id]`), así que las estadísticas no se parten por sesión. Los fallos se etiquetan por causa: `llm_no_disponible (HTTP 503)` es el aviso del simulador cuando Groq rechaza o limita la petición (cuota del plan gratuito); cualquier otro fallo aparece como `http_<código>`, `respuesta_invalida` o `red_<excepción>`.

### Perfil de carga y entorno

| Dato | Valor |
|:--|:--|
| Herramienta | Locust 2.48.0 (headless), Python 3.13.7 |
| Niveles | 1, 2, 4 y 8 usuarios, en corridas separadas; todos los usuarios del nivel arrancan a la vez (spawn rate = usuarios) |
| Duración | 90 s por nivel, con 60 s de pausa entre niveles para que se recupere la cuota de Groq |
| Tope de turnos de chat | 20 / 40 / 70 / 100 por nivel (máximo 230 en total, para no agotar la cuota compartida). Se usaron 201 |
| Servidor | Uvicorn local, un proceso, `CASE_STORE=local`, `SESSION_STORE=memoria`, `RAG_BACKEND=local` (sin RAG embebido ni remoto), `LANGSMITH_TRACING=false`, sin Supabase; modelo `openai/gpt-oss-20b` en Groq con un pool de 3 claves leídas del `.env` (no se registran) |
| Equipo | Windows 10 Pro 10.0.19045, Intel Core i5-10400 @ 2.90 GHz (12 hilos), 23,8 GiB de RAM; generador de carga y servidor en el mismo equipo |
| Versión ensayada | commit `793223133c13d699e70ff3a3a6359643c47b5c53` (rama `main`) |
| Fecha y hora | 16/12/2026, 14:23–14:32 (hora de Perú) |
| Ejecutor | Rodrigo Nicolás Flores Álvarez |

### Cómo ejecutarla desde un clon limpio

~~~powershell
# 1. Entorno del backend y dependencias de la prueba
npm install
npm run setup -- --extras dev
backend/.venv/Scripts/python.exe -m pip install -r pruebas_validacion_final/requirements-pruebas.txt

# 2. Claves de Groq: copiar .env.example a .env y completar GROQ_API_KEYS (solo las lee el servidor)
copy .env.example .env

# 3. Levanta el backend local, corre los 4 niveles y guarda la evidencia
backend/.venv/Scripts/python.exe pruebas_validacion_final/07_carga/locust/ejecutar_locust.py --env-file .env --salida pruebas_validacion_final/07_carga/resultados/locust_AAAAMMDD

# 4. Resumen por nivel (IC 95 % de Wilson) y gráficos
backend/.venv/Scripts/python.exe pruebas_validacion_final/07_carga/locust/analizar_locust.py pruebas_validacion_final/07_carga/resultados/locust_AAAAMMDD
~~~

Para un solo nivel contra un servidor ya levantado (por ejemplo `npm start` en el puerto 3000):

~~~powershell
cd pruebas_validacion_final/07_carga/locust
$env:LOCUST_MAX_TURNOS = "70"
../../../backend/.venv/Scripts/python.exe -m locust -f locustfile.py --headless -u 4 -r 4 -t 90s -H http://127.0.0.1:3000 --csv salida/nivel_04u --csv-full-history --html salida/nivel_04u.html
~~~

El comando exacto de cada nivel quedó en [`ejecucion.json`](resultados/locust_20261216/ejecucion.json) y en la consola.

### Resultados por nivel

**Todas las peticiones** (las cinco rutas del escenario):

| Usuarios | Peticiones | Fallos | p50 (ms) | p95 (ms) | p99 (ms) | RPS | Error % [IC 95 % Wilson] |
|---:|---:|---:|---:|---:|---:|---:|:--|
| 1 | 28 | 0 | 510 | 1 100 | 1 252 | 0,32 | 0,0 % [0,0 – 12,1] |
| 2 | 52 | 0 | 500 | 1 400 | 1 965 | 0,60 | 0,0 % [0,0 – 6,9] |
| 4 | 105 | 1 | 86 | 1 800 | 2 100 | 1,19 | 1,0 % [0,2 – 5,2] |
| 8 | 206 | 21 | 100 | 2 200 | 4 200 | 2,30 | 10,2 % [6,8 – 15,1] |

**Turnos de chat** (`POST /api/ai/sessions/[id]/message`, la única ruta que llama al modelo):

| Usuarios | Turnos | Fallos | p50 (ms) | p95 (ms) | p99 (ms) | Turnos/s | Error % [IC 95 % Wilson] |
|---:|---:|---:|---:|---:|---:|---:|:--|
| 1 | 15 | 0 | 880 | 1 252 | 1 252 | 0,17 | 0,0 % [0,0 – 20,4] |
| 2 | 28 | 0 | 910 | 1 500 | 1 965 | 0,32 | 0,0 % [0,0 – 12,1] |
| 4 | 56 | 1 | 880 | 1 800 | 4 400 | 0,64 | 1,8 % [0,3 – 9,5] |
| 8 | 102 | 21 | 980 | 1 600 | 2 400 | 1,14 | 20,6 % [13,9 – 29,4] |

**Fallos por causa** ([`fallos_por_causa.csv`](resultados/locust_20261216/fallos_por_causa.csv)): los 22 fallos son `llm_no_disponible (HTTP 503)` en el turno de chat, es decir, Groq rechazó o limitó la petición y el gateway agotó las 3 claves del pool. **No hubo ningún otro tipo de fallo**: 0 errores en `/api/caso`, creación de sesión, eventos y cierre, 0 excepciones del cliente y 0 errores 5xx de otra causa. El registro del servidor cuenta 23 avisos `[llm] proveedor_no_disponible`: el adicional corresponde a una petición que seguía en curso cuando Locust cerró el nivel de 8 usuarios y no llegó a contarse.

![Latencia p50 y p95 de los turnos de chat](resultados/locust_20261216/grafico_latencia.png)

![RPS y tasa de error con IC 95 %](resultados/locust_20261216/grafico_rps_fallos.png)

### Interpretación

- **Caudal.** El RPS crece casi linealmente con los usuarios (0,32 → 0,60 → 1,19 → 2,30), así que entre 1 y 8 estudiantes el backend no se satura: el ritmo lo marca el tiempo de pensar del estudiante, no el servidor.
- **Latencia del turno.** La mediana del turno de chat se mantiene en torno a 0,9–1,0 s en todos los niveles; el p95 sube de 1,25 s a 1,5–1,8 s. Algunos turnos responden en 30–40 ms porque el orquestador los resuelve sin el modelo (por ejemplo, pedidos de exámenes que entrega el agente de laboratorio). En el nivel de 8 usuarios el p95 del turno baja respecto del de 4 porque Locust incluye en los percentiles los 503, que el gateway devuelve rápido.
- **Errores.** Hasta 2 usuarios no hubo fallos; con 4 hubo 1 de 56 turnos y con 8 usuarios fallaron 21 de 102 turnos (20,6 %, IC 95 % 13,9–29,4 %). Todos son por la cuota del proveedor (plan gratuito de Groq, límite de peticiones por minuto por clave), no por el backend. Con ~1,1 turnos/s (≈ 68 por minuto) se supera lo que admiten 3 claves gratuitas.
- **Hallazgo del sistema.** `GET /api/caso` es la ruta propia más lenta y la que más se degrada con la concurrencia (p50 520 ms con 1 usuario, 930 ms con 8; p95 4,2 s con 8), porque en cada petición vuelve a leer y validar los 43 archivos JSON del catálogo local (`load_curated_cases`). Guardar el catálogo en memoria al arrancar lo bajaría a milisegundos. Crear la sesión, leer eventos y cerrar se mantienen por debajo de 200 ms en todos los niveles.

### Límites

- Servidor y generador de carga en el mismo equipo, con un solo proceso de Uvicorn; no mide el despliegue en Render ni la red.
- Muestras pequeñas en los niveles bajos (15 y 28 turnos), por eso los IC de 1 y 2 usuarios son anchos; el tope de turnos se fijó para no agotar la cuota de Groq compartida por el equipo.
- El resultado de los niveles altos depende de la cuota disponible en las claves de Groq en ese momento y de la pausa entre niveles; el 503 es el comportamiento previsto del simulador cuando el proveedor no responde.
- La prueba usa sesiones en memoria y catálogo local; con Supabase aparecerían latencias de red adicionales en sesiones y catálogo.

### Archivos de la corrida con Locust

Carpeta [`resultados/locust_20261216/`](resultados/locust_20261216/):

| Archivo | Contenido |
|:--|:--|
| `nivel_XXu_stats.csv` | Estadísticas por ruta y totales (`--csv`) de cada nivel (01, 02, 04, 08) |
| `nivel_XXu_stats_history.csv` | Evolución segundo a segundo (`--csv-full-history`) |
| `nivel_XXu_failures.csv` / `nivel_XXu_exceptions.csv` | Fallos agrupados por ruta y causa / excepciones del cliente (vacío) |
| `nivel_XXu.html` | Informe HTML de Locust |
| [`consola_locust.txt`](resultados/locust_20261216/consola_locust.txt) | Consola completa de la corrida |
| [`servidor_uvicorn.txt`](resultados/locust_20261216/servidor_uvicorn.txt) | Registro del servidor |
| [`ejecucion.json`](resultados/locust_20261216/ejecucion.json) | Fecha, ejecutor, equipo, versiones, commit, comandos y configuración (sin secretos); estado de la API antes y después |
| [`resumen_por_nivel.csv`](resultados/locust_20261216/resumen_por_nivel.csv) / `.json` | Tablas de arriba con IC 95 % de Wilson |
| [`fallos_por_causa.csv`](resultados/locust_20261216/fallos_por_causa.csv) | Fallos clasificados |
| `grafico_latencia.png`, `grafico_rps_fallos.png` | Gráficos |

Código: [`locust/locustfile.py`](locust/locustfile.py) (escenario), [`locust/ejecutar_locust.py`](locust/ejecutar_locust.py) (levanta el servidor y corre los niveles), [`locust/analizar_locust.py`](locust/analizar_locust.py) (resumen y gráficos).

## Archivos citados por el informe PDF

El informe PDF describe la corrida del 02/12/2026 y cita sus archivos en `Entregables/Casos_de_Prueba_Seis_Baterias/Evidencias/Carga_y_Humo_20261202/`. Esa carpeta **nunca se subió al repositorio** (no aparece en ningún commit) ni se conserva en el equipo, así que los archivos originales no se pueden recuperar. Esta es la correspondencia con lo que hay ahora:

| Archivo citado en el PDF | Estado | Equivalente en el repositorio |
|:--|:--|:--|
| `entorno.json`, `ejecucion.json` | Original perdido | [`resultados/locust_20261216/ejecucion.json`](resultados/locust_20261216/ejecucion.json) (Locust) y `carga_meta_validacion_final_r*.json` (09/12) |
| `Carga/carga_peticiones_20261202_r01.csv`, `r02.csv`, `r03.csv` | Original perdido | `carga_peticiones_validacion_final_r1..r3.csv` (misma prueba repetida el 09/12) |
| `Carga/carga_resumen_*.csv` | Original perdido | `carga_resumen_validacion_final_r1..r3.csv` |
| `Carga/consolidado.json` | Regenerado | [`resultados/consolidado.json`](resultados/consolidado.json), a partir de las tres repeticiones del 09/12 |
| `Carga/consola_r01.txt`, `consola_r02.txt`, `consola_r03.txt` | Original perdido | [`carga_consola_validacion_final.txt`](resultados/carga_consola_validacion_final.txt) (las tres repeticiones en un archivo) |
| `Carga/terminal_carga.png` | Regenerado | [`resultados/terminal_carga.png`](resultados/terminal_carga.png) (consola renderizada, no captura de pantalla) |
| `Carga/terminal_rondas.png`, `sistema_despues_de_la_carga.png` | No se puede regenerar | Eran capturas de pantalla de ese día; la corrida con Locust deja en su lugar la consola completa y el informe HTML por nivel |
| `Carga/navegador.json` | No se puede regenerar | Era el control en Chromium después de la carga del 02/12; el recorrido equivalente en Chromium está en la [prueba de humo del 16/12](../08_humo/resultados/20261216/navegador.json) |
| `Graficos/` | Reemplazado | `grafico_latencia.png` y `grafico_rps_fallos.png` de la corrida con Locust |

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
