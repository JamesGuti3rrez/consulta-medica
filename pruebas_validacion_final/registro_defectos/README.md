# Registro de defectos y horas

Registro pedido por el docente para el cierre del proyecto. Generado el 16/12/2026 con
[`generar_registro.py`](generar_registro.py) a partir del historial de git y de la lista curada
[`defectos_curados.json`](defectos_curados.json). Solo incluye defectos con evidencia verificable en el repositorio.

## Archivos

| Archivo | Contenido |
|:--|:--|
| [`registro_defectos.xlsx`](registro_defectos.xlsx) | Hojas **Defectos**, **Resumen**, **Fuentes y método** y **Commits revisados** |
| [`registro_defectos.csv`](registro_defectos.csv) | Los mismos datos de la hoja Defectos (UTF-8, separador «;») |
| [`defectos_curados.json`](defectos_curados.json) | Campos decididos a mano: descripción, severidad, estado, evidencia, fecha de detección y commits |
| [`generar_registro.py`](generar_registro.py) | Vuelve a generar todo desde git y el JSON |
| [`evidencias/`](evidencias/) | Sondeo del detector de alergias (DEF-040 y DEF-041), con su salida del 16/12/2026 |

## Resumen

- **51 defectos**: 41 corregidos, 7 abiertos y
  3 aceptados como limitación.
- Por severidad: 3 críticos, 11 altos, 20 medios y
  17 bajos.
- Mediana del tiempo hasta la corrección: **0,01 días** (26 de 41 corregidos tienen fecha de
  detección documentada).

| ID | Defecto | Severidad | Estado | Corrección | Tiempo hasta corrección |
|:--|:--|:--|:--|:--|:--|
| DEF-001 | Fuente MedQA sin fijar y descarga sin límite de tiempo | media | corregido | de2b026 | Mismo día (detección sin hora) |
| DEF-002 | El extractor modificaba data/raw y generaba candidatos duplicados | alta | corregido | 3bc5fa8 | Mismo día (detección sin hora) |
| DEF-003 | Textos de PED-010 y MED-008 no fieles a la fuente | media | corregido | a00a66a | Mismo día (detección sin hora) |
| DEF-004 | Alias de paciente fuera de orden | baja | corregido | 129edda | Mismo día (detección sin hora) |
| DEF-005 | Casos sin trazabilidad al archivo y línea de MedQA | baja | corregido | e88c1ee | Mismo día (detección sin hora) |
| DEF-006 | La API ignoraba la especialidad: todas cargaban el mismo caso | alta | corregido | 0dab41d | Mismo día (detección sin hora) |
| DEF-007 | La comprobación del banco de origen se omitía sin fallar | media | corregido | 48e7e8c | Mismo día (detección sin hora) |
| DEF-008 | Los agentes inventaban síntomas en sus respuestas | alta | corregido | 3482548 | Sin fecha de detección documentada |
| DEF-009 | La respuesta del agente omitía cifras del dato | media | corregido | ae0891c | Sin fecha de detección documentada |
| DEF-010 | Sesiones en memoria: HTTP 404 en cada pregunta del sitio publicado | crítica | corregido | 76c6ab3 | Mismo día (detección sin hora) |
| DEF-011 | Una clave de Groq rechazada no pasaba a la siguiente clave del pool | media | corregido | 1c4228b | Sin fecha de detección documentada |
| DEF-012 | Índice RAG desactualizado: datos autorizados se perdían en silencio | alta | corregido | 98f125c | Mismo día (detección sin hora) |
| DEF-013 | Pedido genérico de examen respondido con «Ese examen no se realizó» | alta | corregido | f112e66 | Sin fecha de detección documentada |
| DEF-014 | Diferenciales sin ningún dato que los descarte | media | corregido | ae7fedf | Sin fecha de detección documentada |
| DEF-015 | IDOR: cualquier consulta se leía y escribía sin comprobar al dueño | crítica | corregido | cd54a74 | 10 min |
| DEF-016 | Consultas de invitado sin credencial | crítica | corregido | ac7c0e1 | 18 min |
| DEF-017 | Cierre de una consulta ajena con su evaluación | alta | corregido | cd54a74 | 10 min |
| DEF-018 | Los accesos denegados no quedaban registrados | media | corregido | cd54a74 | 10 min |
| DEF-019 | SUPABASE_URL del .env apuntaba a un proyecto inexistente | media | corregido | — | 2 d (detección fechada solo por día) |
| DEF-020 | La batería de la fase 18 se cae con los casos sintéticos (KeyError) | baja | abierto | — | — |
| DEF-021 | Scripts colgados con LangSmith activo y cupo agotado (429) | baja | abierto | — | — |
| DEF-022 | Migraciones 0001 y 0007 no aplicadas en la Supabase de producción | alta | abierto | — | — |
| DEF-023 | Claves de Groq del entorno Preview de Vercel no funcionan | media | abierto | — | — |
| DEF-024 | Las pruebas dependían del .env de quien las corre | baja | corregido | 6464160 | 3 d 5 h |
| DEF-025 | El diagnóstico y las hipótesis no se guardaban en la consulta | media | corregido | 169c005 | Sin fecha de detección documentada |
| DEF-026 | El reporte leía la parte protegida del caso fuera de los motores | baja | corregido | 8f1d254 | Sin fecha de detección documentada |
| DEF-027 | Datos con valor y unidad salían vacíos en el reporte | baja | corregido | 0a1d735 | Sin fecha de detección documentada |
| DEF-028 | Dato revelado con la etiqueta repetida en la hoja | baja | corregido | c5fafb5 | Sin fecha de detección documentada |
| DEF-029 | Preguntas clave con el enunciado completo como nombre | baja | aceptado como limitación | — | — |
| DEF-030 | La voz neuronal fallaba sin reintento antes del primer trozo | baja | corregido | a887a05 | Sin fecha de detección documentada |
| DEF-031 | PR #3 sin el dataset del benchmark: 3 pruebas fallan | media | corregido | ab4e89b | Mismo día (detección sin hora) |
| DEF-032 | conftest.py vaciaba SUPABASE_URL también en las suites en vivo | media | corregido | ab4e89b | Mismo día (detección sin hora) |
| DEF-033 | Sin hallazgos registrados, el doctor pedía al estudiante describirlos | media | corregido | 43435aa | 24 min |
| DEF-034 | El paciente respondía «No entendí bien» si el generador sintético rechazaba | media | corregido | 43435aa | 24 min |
| DEF-035 | «¿Desde cuándo tiene la molestia?» respondido con el año de un antecedente | alta | corregido | 43435aa | 24 min |
| DEF-036 | Sin la tabla diagnosticos_finales, el cierre del alumno respondía 503 | alta | corregido | 8ba0758 | Mismo día (detección sin hora) |
| DEF-037 | El doctor cambiaba de voz entre frases | baja | corregido | 386f2af | Sin fecha de detección documentada |
| DEF-038 | Pedidos de varios exámenes enrutados a un solo agente | media | corregido | 8f9d917 | Sin fecha de detección documentada |
| DEF-039 | Regresión: palabras sueltas o exámenes negados contaban como segundo pedido | media | corregido | d0723ad | Sin fecha de detección documentada |
| DEF-040 | Alertas falsas de alergia cuando la anamnesis niega la alergia | media | corregido | 5b1dc7b | Sin fecha de detección documentada |
| DEF-041 | Límites del detector de alergias tras el parche (falsos negativos) | media | corregido | f5919a3 | 2 h 1 min |
| DEF-042 | HTTP 503 por cuota del modelo de lenguaje (Groq) | media | aceptado como limitación | — | — |
| DEF-043 | Recall de evidencia bajo cuando el estudiante hace varias preguntas en un turno | media | abierto | — | — |
| DEF-044 | Tiempo de espera intermitente en el E2E (R4.6) | baja | aceptado como limitación | — | — |
| DEF-045 | Con datos sintéticos, «¿qué lo trae a consulta?» recibía «No entendí bien» | alta | corregido | f14194c | Sin fecha de detección documentada |
| DEF-046 | Caso 40 de la suite TA-011 demasiado estricto con el websocket | baja | corregido | 9e2caae | 1 min |
| DEF-047 | Transiciones de la máquina de estados sin ninguna prueba | baja | corregido | f5919a3 | 1 h 47 min |
| DEF-048 | La suite no se podía reproducir desde un clon limpio (15 errores) | alta | corregido | f5919a3 | 6 h 17 min |
| DEF-049 | GET /api/caso relee y valida los 43 casos en cada petición | baja | abierto | — | — |
| DEF-050 | El despliegue en Render no envía trazas a LangSmith | baja | abierto | — | — |
| DEF-051 | Los registros .log citados por los informes no se versionaban | baja | corregido | f5919a3 | 1 h 7 min |

## Columnas de la hoja Defectos

| Columna | Qué contiene |
|:--|:--|
| ID | Identificador DEF-NNN |
| Título / Descripción | Qué falla y cómo se manifiesta |
| Detección (cómo y dónde) | Prueba, auditoría o registro que lo mostró |
| Evidencia | Rutas del repositorio o commits donde se comprueba |
| Fecha de detección | Fecha de la evidencia más temprana (hora de Lima); vacía si no hay una separada |
| Severidad / Razón | crítica, alta, media o baja, con el motivo en una línea |
| Módulo | Parte del sistema afectada |
| Estado | corregido, abierto o aceptado como limitación |
| Commit de corrección / Fecha / Autor (git) / Integrante | Datos del commit que corrige, leídos de git |
| Commit que lo introdujo / Fecha de introducción | Solo si el diff permite identificarlo |
| Tiempo hasta corrección (días y texto) | Fecha de corrección menos fecha de detección |
| Vida del defecto | Fecha de corrección menos fecha del commit que lo introdujo |
| Días abierto | Para abiertos y limitaciones: días desde la detección hasta la fecha del registro |
| Horas registradas (git) — estimación / Base | Lapso entre commits del arreglo el mismo día; ver Método |
| Horas reales (completar por el equipo) | En blanco: no hay hojas de tiempo |
| Notas | Contexto, mitigaciones y relación con otros defectos |

## Método

1. Se listaron los commits cuyo mensaje sugiere una corrección (`git log -i -E --grep` con corrige, corrección,
   arregla, fix, error, defecto, bug, falla, alergia, evita…) y se leyó su diff. La hoja **Commits revisados**
   muestra cada uno y el defecto al que se asoció, o por qué no se asoció.
2. Se recorrieron las carpetas `pruebas/NN_*/` (README, `ejecucion/`, `intentos/`, `resultados/`) y los informes
   con tabla de defectos (`INFORME_TA-011.md` §6 e `INFORME_HU-006.md` §5), además de las corridas de la validación
   final (caja negra, agentes, disponibilidad y E2E).
3. Para el motor de seguridad se compararon las versiones de `backend/server/engine/safety/service.py` antes y
   después de `5b1dc7b` con [`evidencias/sondeo_alergias.py`](evidencias/sondeo_alergias.py).
4. La fecha y el autor de cada corrección salen de git; el resto lo decide una persona en el JSON.

**Horas.** El proyecto no tiene hojas de tiempo y este registro no inventa horas de esfuerzo:

- *Tiempo hasta corrección*: tiempo transcurrido entre la evidencia de detección y el commit de corrección.
- *Horas registradas (git) — estimación*: lapso entre el primer y el último commit del mismo arreglo, del mismo
  autor y el mismo día. Varios commits se crearon en lote, así que el lapso puede ser 0; no son horas de trabajo.
- *Horas reales (completar por el equipo)*: en blanco, para que cada integrante anote su esfuerzo.

## Limitaciones

- Sin gestor de incidencias, varios defectos no tienen fecha de detección separada de la corrección.
- Las marcas de tiempo de git son de creación del commit, no del trabajo; dependen del reloj de cada equipo.
- Los defectos de entorno (`.env`, Supabase de producción, claves del preview de Vercel) no siempre tienen commit.
- Un integrante aparece con dos nombres de autor (`rodrigoflores2411` y `Rodrigo Flores`); la columna Integrante
  los une.

## Cómo regenerarlo

```powershell
backend\.venv\Scripts\python.exe pruebas_validacion_final\registro_defectos\generar_registro.py
```

Para repetir el sondeo de alergias (desde `backend`):

```powershell
.venv\Scripts\python.exe ..\pruebas_validacion_final\registro_defectos\evidencias\sondeo_alergias.py
```

## Hallazgos del 16/12/2026

- **DEF-050 (LangSmith en Render).** `GET https://consulta-medica-c51w.onrender.com/api/ai/status` respondió `langsmith_enabled: true`. Se envió un turno de invitado (caso CIR-005, 16/12/2026 14:14 hora de Perú) y luego se consultaron con la API de LangSmith todos los proyectos del equipo: ninguno registró ese turno, y la última traza de `paciente-virtual-sma` era del 27/11/2026. Ese mismo día, el servidor ejecutado en local con `LANGSMITH_TRACING=true` sí registró su turno (`sma_turn`) en `paciente-virtual-sma`. Conclusión: el código traza; la clave configurada en Render no apunta al espacio de trabajo del equipo.
- **DEF-041 (alergias)** quedó corregido en el commit `f5919a3`; ver `evidencias/sondeo_alergias_20261216_tras_correccion.txt`.
- **DEF-047, DEF-048, DEF-049 y DEF-051** salieron de la revisión del docente y de las corridas del 16/12 (grafo de estados, clon limpio, Locust y archivos citados por los informes).
