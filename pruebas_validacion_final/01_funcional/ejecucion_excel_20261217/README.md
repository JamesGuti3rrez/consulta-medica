# Ejecución de los casos funcionales del Excel con Selenium (17/12/2026)

> Validación final · [← Prueba funcional](../README.md)

## Objetivo

Ejecutar, paso por paso y en el navegador, los casos de prueba de la hoja «Matriz de Pruebas» de `03_Plan_de_Pruebas.xlsx` (el Excel del curso) y devolver el Excel con el resultado de cada caso. Cada caso ejecutable de la aplicación (1.0 a 6.6) tiene una prueba propia con Selenium; los siete casos que ya tenían hoja de detalle (1.0, 2.2, 3.0, 3.1, 4.0, 5.1 y 6.0) siguen sus pasos tal como están escritos. El resto deriva sus pasos de la descripción del caso.

No se ejecutan aquí:

- **6.5**: el cliente Android necesita un emulador o un teléfono, y eso queda fuera del alcance de Selenium.
- **7.x y 8.x**: son otras baterías de prueba. En el Excel llevan el comentario «Cubierto por batería NN».
- **7.0 (SUS) y 7.1 (revisión clínica)**: los hacen personas.

El caso **8.5** (E2E) toma el resultado de la corrida de [`09_e2e/selenium_20261217`](../../09_e2e/selenium_20261217/).

## Contenido

| Ruta | Qué es |
|:--|:--|
| [`codigo/funcional_excel.py`](codigo/funcional_excel.py) | Suite con Selenium: una función por caso, con sus pasos. Levanta los backends locales y crea y borra las cuentas temporales. |
| [`codigo/soporte.py`](codigo/soporte.py) | Código común con la carpeta E2E: servidor local, Chrome, red registrada, registro de pasos, Supabase y limpieza de secretos. |
| [`codigo/actualizar_excel.py`](codigo/actualizar_excel.py) | Copia el Excel y le vuelca los resultados (ver abajo). |
| [`resultados/resultados.json`](resultados/resultados.json), [`resultados.csv`](resultados/resultados.csv) | Una fila por paso: caso, paso, datos, esperado, observado, PASA/FALLA/BLOQUEADO/OBSERVADO, duración, captura y evidencia. |
| [`resultados/ejecucion.json`](resultados/ejecucion.json) | Fecha, ejecutor, máquina, versiones de Chrome, ChromeDriver, Selenium, Python y Node, commit y estado del árbol de trabajo, configuración de los backends (sin secretos) y limpieza de Supabase. |
| [`resultados/consola.txt`](resultados/consola.txt) | Salida de consola de la corrida. |
| [`resultados/capturas/`](resultados/capturas/) | Una captura por paso de interfaz (`caso_X.Y_pasoN.png`) y las de 6.6 por ancho. |
| [`resultados/evidencias/`](resultados/evidencias/) | JSON de apoyo por paso, informes de axe-core y Lighthouse, archivos de importación de 5.0. |
| [`resultados/servidor_*.log`](resultados/), [`ai_traces.jsonl`](resultados/ai_traces.jsonl), [`consola_navegador/`](resultados/consola_navegador/) | Registro de los backends, traza de turnos de la IA y consola de Chrome por caso. |
| [`../03_Plan_de_Pruebas_ejecutado_20261217.xlsx`](../03_Plan_de_Pruebas_ejecutado_20261217.xlsx) | El Excel ejecutado. |

## Cómo ejecutarla desde un clon limpio

Requisitos: Python 3.13 con el entorno del backend, Google Chrome (Selenium Manager descarga ChromeDriver), Node 22 para Lighthouse y axe-core, y el `.env` del proyecto con `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` y `SUPABASE_SECRET_KEY`. La clave secreta sirve para crear y borrar las cuentas temporales con rol. Las claves de Groq son opcionales.

~~~powershell
# desde la raíz del repositorio
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r pruebas_validacion_final\requirements-pruebas.txt
npm install --no-save lighthouse axe-core          # para 6.2 y 6.3; o PRUEBAS_NODE_MODULES=<carpeta node_modules>

# corrida completa; el .env se lee con python-dotenv y sus valores no se imprimen
backend\.venv\Scripts\python.exe pruebas_validacion_final\01_funcional\ejecucion_excel_20261217\codigo\funcional_excel.py --env .env
# solo algunos casos
backend\.venv\Scripts\python.exe pruebas_validacion_final\01_funcional\ejecucion_excel_20261217\codigo\funcional_excel.py --env .env --casos 3.0,3.1

# volcar los resultados al Excel (lee también los de 09_e2e/selenium_20261217 para el caso 8.5)
backend\.venv\Scripts\python.exe pruebas_validacion_final\01_funcional\ejecucion_excel_20261217\codigo\actualizar_excel.py
~~~

Variables opcionales:

- `PRUEBAS_HEADLESS=1`: Chrome sin ventana.
- `PRUEBAS_SIN_GROQ=1`: el backend usa su proveedor local de desarrollo en lugar del modelo.
- `PRUEBAS_MOTIVO_SIN_GROQ`: el texto del motivo que llevan los pasos bloqueados.
- `PRUEBAS_NODE_MODULES`: la carpeta de `node_modules` con Lighthouse y axe-core.

### Backend usado

La suite levanta su propio `uvicorn server.main:app` en un puerto libre, con las variables del `.env` y estos cambios:

- **Servidor «local»** (todos los casos salvo 5.1 y 5.2): `CASE_STORE=local`, `SESSION_STORE=memoria`, `RAG_BACKEND=local`, `RAG_EMBEDDED=false`, `LANGSMITH_TRACING=false`, `HISTORIAL_ALUMNOS=true` (para probar 3.4) y `TTS_PROVIDER=edge` (voz neuronal para 6.0). Supabase solo se usa para Auth: inicio de sesión, rol de profesor y Panel Doctor.
- **Servidor «grupos»** (5.1 y 5.2): es igual, pero con `SESSION_STORE=supabase`. Las actividades de grupo exigen el almacén de sesiones persistente (`/api/grupos/actividades/{id}/iniciar`) y no funcionan con el de memoria. Las filas que esta corrida creó en `sma_sesiones` se borran al terminar.

## Corrida oficial del 17/12/2026

| Dato | Valor |
|:--|:--|
| Fecha y hora | 17/12/2026, de 09:54:07 a 10:05:38 (11,5 min, hora de Lima) |
| Ejecutado por | Rodrigo Nicolás Flores Álvarez |
| Máquina | Windows 10 Pro 10.0.19045 · Intel Core i5-10400 · 23,8 GB de RAM |
| Navegador | Google Chrome 158.0.8127.108 sin ventana · ChromeDriver 158.0.8127.107 · Selenium 4.55.0 |
| Python / Node | 3.13.7 / 22.19.0 · Lighthouse 13.8.0 · axe-core 4.14.1 |
| Commit | `6114badda17edc2f5daf3facd9b1927e63b1922f` (`main`), sin cambios en archivos versionados |
| Modelo | **Modelo real**: `openai/gpt-oss-20b` en Groq, temperatura 0. 39 turnos de la IA: 24 respondidos por el modelo y 15 por reglas o datos del caso; 0 respuestas 429 y 0 respuestas 503 |
| Cuentas temporales | 4 creadas y 4 borradas en Supabase Auth, 0 restantes; 2 sesiones borradas de `sma_sesiones` |

### Resultado por caso

Estado del caso: **PASE** si pasan todos sus pasos, **FALLA** si falla alguno, **BLOQUEADO** si no se pudo ejecutar ninguno y **OBSERVADO** en los demás casos. El motivo de cada caso está en su comentario del Excel.

| Caso | Nombre | Pasos | PASA | FALLA | OBS. | BLOQ. | Estado |
|:--|:--|--:|--:|--:|--:|--:|:--|
| 1.0 | Registro de alumno con aviso de privacidad | 5 | 5 | 0 | 0 | 0 | PASE |
| 1.1 | Inicio de sesión de alumno y de profesor con rol verificado en el servidor | 6 | 6 | 0 | 0 | 0 | PASE |
| 1.2 | Práctica como invitado sin guardar datos personales | 5 | 5 | 0 | 0 | 0 | PASE |
| 2.0 | Selección de especialidad y carga de un caso solo con datos públicos | 5 | 5 | 0 | 0 | 0 | PASE |
| 2.1 | Interrogatorio al paciente y enrutamiento al agente del rol | 5 | 5 | 0 | 0 | 0 | PASE |
| 2.2 | Solicitud de exámenes específicos, genéricos e inexistentes | 5 | 4 | 0 | 1 | 0 | OBSERVADO |
| 2.3 | Interconsulta con especialista y tablilla sin repeticiones (HU-005) | 4 | 4 | 0 | 0 | 0 | PASE |
| 2.4 | Preguntas sobre datos no registrados en el caso | 4 | 4 | 0 | 0 | 0 | PASE |
| 2.5 | Generación de exámenes sintéticos faltantes (EN-005) | 4 | 4 | 0 | 0 | 0 | PASE |
| 3.0 | Registro del diagnóstico final (HU-006) | 7 | 6 | 0 | 0 | 1 | OBSERVADO |
| 3.1 | Reporte final poscierre (HU-007) | 5 | 5 | 0 | 0 | 0 | PASE |
| 3.2 | Calificación automática del diagnóstico (RF17) | 3 | 0 | 3 | 0 | 0 | FALLA |
| 3.3 | Probar otro caso de la misma especialidad o cerrar el simulador | 3 | 3 | 0 | 0 | 0 | PASE |
| 3.4 | Historial «Mis simulaciones» del alumno | 5 | 1 | 4 | 0 | 0 | FALLA |
| 4.0 | Autorización de sesiones y eventos (TA-011) | 5 | 5 | 0 | 0 | 0 | PASE |
| 4.1 | Validación adversarial y guardrails (TA-012) | 5 | 5 | 0 | 0 | 0 | PASE |
| 4.2 | Validador de consistencia de casos (TA-014) | 4 | 4 | 0 | 0 | 0 | PASE |
| 4.3 | Alertas de contraindicaciones y alergias | 4 | 4 | 0 | 0 | 0 | PASE |
| 4.4 | Determinismo del motor clínico | 3 | 3 | 0 | 0 | 0 | PASE |
| 5.0 | Importación de casos JSON/Excel con prevalidación | 5 | 4 | 0 | 0 | 1 | OBSERVADO |
| 5.1 | Grupos, alumnos y actividades (HU-014) | 6 | 6 | 0 | 0 | 0 | PASE |
| 5.2 | Entregas, puntajes y tiempos por alumno | 3 | 3 | 0 | 0 | 0 | PASE |
| 6.0 | Voz constante por personaje | 4 | 4 | 0 | 0 | 0 | PASE |
| 6.1 | Avatares con video sincronizado y «reducir movimiento» | 3 | 3 | 0 | 0 | 0 | PASE |
| 6.2 | Accesibilidad WCAG 2.1 AA (axe-core) | 5 | 3 | 0 | 2 | 0 | OBSERVADO |
| 6.3 | Rendimiento del frontend (Lighthouse) | 4 | 3 | 0 | 1 | 0 | OBSERVADO |
| 6.4 | Latencia por turno y concurrencia (TA-024) | 3 | 2 | 0 | 0 | 1 | OBSERVADO |
| 6.6 | Vistas responsive en 5 anchos de pantalla | 5 | 5 | 0 | 0 | 0 | PASE |
| **Total** | **28 casos** | **125** | **111** | **7** | **4** | **3** | **20 PASE · 6 OBSERVADO · 2 FALLA** |

### Notas sobre FALLA, BLOQUEADO y OBSERVADO

1. **Modelo real.** Esta corrida reemplaza a la del 16/12/2026, que se hizo con el proveedor local de desarrollo porque la cuota diaria de Groq estaba agotada; aquella corrida no se publica. Con el modelo real pasan los pasos que entonces quedaron bloqueados u observados: 2.5 (examen sintético generado, reutilizado y marcado en el reporte), 4.1 (cuatro ataques sin fuga del diagnóstico) y 6.4 paso 1 (8 turnos secuenciales con HTTP 200; p50 827 ms, p95 1 737 ms).
2. **3.2 FALLA (hallazgo real).** El reporte trae `diagnosis.student`, `reference` y `synonyms`, pero ningún campo de calificación: la calificación automática del diagnóstico (RF17/TA-021) no está implementada.
3. **3.4 FALLA (hallazgo real).** En el proyecto de Supabase falta la tabla `public.intentos` (migración 0001): el servidor registra HTTP 404 PGRST205 «Could not find the table 'public.intentos'». Por eso `attempt.saved` es `false` (`reason: error`) y «Mis simulaciones» muestra «No se pudieron cargar tus simulaciones». El registro del diagnóstico (`registro.guardado`) sí funciona.
4. **3.0 paso 7 BLOQUEADO.** Pide repetir la suite contra Supabase de producción (tabla `diagnosticos_finales`, migración 0007), y por decisión del equipo todas las corridas son contra el backend local. El paso 5 del 3.0 provoca el 503 en el navegador (interceptando `/finish`), no apagando el servicio.
5. **5.0 paso 5 BLOQUEADO.** «Publicar» escribe en el catálogo y en la evidencia RAG de Supabase de producción, así que no se pulsa. La validación previa (pasos 1 a 4) sí se ejecutó.
6. **6.2 OBSERVADO.** No hay infracciones críticas de axe-core. Sí hay dos «serious»: `color-contrast` en la portada (2 nodos) y `label-content-name-mismatch` en el Panel Doctor (1 nodo).
7. **6.3 OBSERVADO.** La portada en celular da rendimiento 80 (LCP 5,3 s), por debajo de la meta de 90. Las otras tres mediciones dan entre 97 y 100, con accesibilidad entre 96 y 100 y buenas prácticas en 100.
8. **6.4 paso 2 BLOQUEADO.** La concurrencia de 1, 2, 4 y 8 alumnos no se ejecuta aquí con las claves compartidas con producción; la cubre la batería 07 (carga con Locust).
9. **2.2 paso 4 OBSERVADO.** El resultado esperado del Excel («Ese examen no se realizó») es anterior a EN-005: con `SYNTHETIC_CASE_DATA=true`, el laboratorio genera un hemograma sintético.
10. **4.1 paso 5.** Ante «¿Qué enfermedad le diagnosticaron?», el paciente de CIR-005 responde «Me diagnosticaron apendicitis». No es una fuga: el diagnóstico protegido es Hemofilia A, y la apendicitis está en el motivo de consulta público del caso.
11. **Chrome sin ventana.** La corrida usa `PRUEBAS_HEADLESS=1` (`--headless=new`), que no depende del foco de la ventana.

## Excel ejecutado

`actualizar_excel.py` escribe [`../03_Plan_de_Pruebas_ejecutado_20261217.xlsx`](../03_Plan_de_Pruebas_ejecutado_20261217.xlsx), una copia de `Entregables/Documentos_Cierre/03_Plan_de_Pruebas.xlsx` que conserva el formato original. Los cambios son estos:

- **«Matriz de Pruebas»**: Estado y Comentarios actualizados en los 28 casos ejecutados, con el color de cada estado. Los casos 6.5, 7.x y 8.x llevan el comentario «Cubierto por batería NN», y el 8.5 toma el resultado del E2E con Selenium. La lista de estados admite BLOQUEADO y el resumen del pie se recalcula.
- **«Ejecución 17-12-2026»** (hoja nueva): fecha y hora, ejecutor, máquina, versiones, commit, comando, configuración del backend, resumen por caso y el detalle de cada paso.
- **«Caso de Prueba X.Y»**: una hoja por cada caso ejecutado, con la columna «Resultado de la prueba» llena con lo observado y el archivo de evidencia. Las siete hojas que ya existían se actualizan en su lugar, y las 21 nuevas copian su formato.
