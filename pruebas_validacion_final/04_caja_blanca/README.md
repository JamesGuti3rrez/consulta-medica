# Prueba de caja blanca

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

## Escenario

Se ejecutan todas las suites del backend midiendo qué líneas del código se recorren, para saber qué módulos están bien probados y cuáles quedan poco ejercitados.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | Caja blanca (cobertura de código) |
| Herramientas | pytest 8.3.4 con pytest-cov |
| Alcance | Todo `backend/server` (6 026 sentencias) |
| Entorno | Local |
| Fecha de la corrida | 16/12/2026, 16:18–16:21 (hora de Perú), commit `aa4d695` |
| Ejecutada por | Rodrigo Nicolás Flores Álvarez, en Windows 10 Pro (i5-10400, 23,8 GB de RAM), Python 3.13.7, Node 22.19.0 |
| Duración | 156,11 s |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
npm install                              # PGlite para tests/groups
npm run setup -- --extras dev,evals      # entorno Python nuevo con pytest-cov y RAGAS
npm run test:coverage
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Pruebas ejecutadas | 983 (983 aprobadas, 0 omitidas; 3 deseleccionadas: las suites «vivo» que llaman al modelo real) |
| Fallidas | 0 |
| Cobertura de líneas | 84,2 % (5 072 de 6 026 sentencias) |
| Transiciones del grafo de estados cubiertas | 29 de 29 |

![Salida de la prueba](resultados/20261216/G13_cobertura_por_modulo.png)

### Archivos de resultado

Corrida oficial del 16/12/2026 (commit `aa4d695`), en [`resultados/20261216/`](resultados/20261216/). La salida original del ejecutor queda en `pruebas/42_cobertura/resultados/20261216_161837/`.

| Archivo | Contenido |
|:--|:--|
| [`G13_cobertura_por_modulo.png`](resultados/20261216/G13_cobertura_por_modulo.png) | Gráfico de cobertura por módulo |
| [`cobertura.json`](resultados/20261216/cobertura.json) | Informe de Coverage.py |
| [`junit.xml`](resultados/20261216/junit.xml) | Salida JUnit de pytest |
| [`matriz_modulos.csv`](resultados/20261216/matriz_modulos.csv) | Cobertura agrupada por módulo funcional |
| [`matriz_modulos.json`](resultados/20261216/matriz_modulos.json) | Lo mismo en JSON |
| [`pytest.txt`](resultados/20261216/pytest.txt) | Salida de consola de pytest |
| [`consola_cobertura.txt`](resultados/20261216/consola_cobertura.txt) | Consola del ejecutor de cobertura |
| [`ejecucion.txt`](resultados/20261216/ejecucion.txt) | Fecha, ejecutor, commit y equipo |

Los archivos sueltos en `resultados/` son de la corrida anterior y se conservan como antecedente.

## Código de prueba

- [`codigo/correr_cobertura.py`](codigo/correr_cobertura.py)
- [`codigo/matriz_modulos.py`](codigo/matriz_modulos.py)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](04_Prueba_caja_blanca_Validacion_final.pdf)
- [Informe editable (Word)](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/04_Prueba_caja_blanca_Validacion_final.docx)

## Alcance

La cobertura indica qué código se ejecutó, no que sea correcto; se lee junto con las pruebas funcionales.

## Grafo de estados

La fase de la consulta es una máquina de estados finita. Sus transiciones se leen del código, no de la documentación:

- `backend/server/engine/state_machine/service.py`, `ClinicalStateMachine.advance()`: decide la fase después de cada turno según la intención que detecta el router (`_TARGET_BY_INTENT`) y el orden de las fases (`_PHASE_ORDER`). La fase solo avanza; nunca retrocede.
- `backend/server/orchestration/service.py`, `MultiAgentSessionService`: `prepare_start()` crea la sesión en PRESENTACION y `finish()` la pasa a FINALIZADA desde cualquier fase abierta.

![Máquina de estados de la consulta](resultados/grafo_estados.png)

**Estados (7):** PRESENTACION (inicial), ANAMNESIS, EXAMENES, HIPOTESIS, DIAGNOSTICO, CIERRE y FINALIZADA (terminal: ninguna intención la cambia y un nuevo mensaje se rechaza con HTTP 409).

**Eventos:** las 10 intenciones del router (`ask_patient`, `ask_assistant`, `examine`, `request_lab`, `request_radiology`, `request_specialist`, `propose_hypothesis`, `propose_diagnosis`, `propose_treatment`, `finish`) y dos rutas de la API (`POST /api/ai/sessions` y `POST /api/ai/sessions/{id}/finish`).

**Guardas de `advance()`** (en orden de evaluación):

| Líneas | Guarda | Resultado |
|:--|:--|:--|
| 47–50 | fase o intención de un tipo no válido | `ValueError` (no es transición) |
| 51→52 | `current == FINALIZADA` | se queda en FINALIZADA |
| 54→55 | `current == CIERRE` | se queda en CIERRE |
| 56→57 | `target == CIERRE` (intención `finish`) | pasa a CIERRE |
| 59 | `orden(destino) > orden(actual)` | avanza a la fase destino |
| 59 | `orden(destino) ≤ orden(actual)` | se queda en la fase actual |

### Cómo se obtuvo

El script [`codigo/grafo_estados.py`](codigo/grafo_estados.py) llama a `advance()` con cada combinación de fase e intención (7 × 10) y, con `sys.settrace`, registra qué línea devuelve el resultado. Así cada transición queda ligada a su rama del código. Luego corre `backend/tests` con un registro que anota qué prueba dispara cada transición (sin red ni modelo: `backend/tests/conftest.py` vacía las claves) y compara con [`cobertura.json`](resultados/cobertura.json). Para regenerar todo, desde la raíz del repositorio:

~~~powershell
backend/.venv/Scripts/python.exe pruebas_validacion_final/04_caja_blanca/codigo/grafo_estados.py --trazar
~~~

Sin `--trazar` se redibuja con la traza guardada. La suite `tests/groups` necesita `npm install` en la raíz; sin eso, sus pruebas se omiten.

### Transiciones y pruebas que las cubren

En la figura, verde continuo indica que alguna prueba dispara la transición; rojo discontinuo, que ninguna lo hace. La traza se tomó el 16/12/2026 ejecutando la suite completa del backend (983 pruebas aprobadas) con el plugin de `grafo_estados.py --trazar`.

| Id | Origen | Destino | Evento (intención o ruta) | Guarda | Líneas / arco | Ejecutada (cobertura.json) | Prueba(s) que la disparan | Estado |
|:--|:--|:--|:--|:--|:--|:--:|:--|:--|
| T00 | ● inicial | PRESENTACION | `POST /api/ai/sessions | POST /api/grupos/actividades/{id}/iniciar` | — | orchestration: 59 | sí | `test_groups::test_client_cannot_set_owner_grade_or_reveal_reference_in_title`, `test_groups::test_closed_assignment_blocks_new_start_and_allows_started_delivery` y 146 más | cubierta |
| T01 | PRESENTACION | ANAMNESIS | `ask_patient | ask_assistant | examine` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_groups::test_complete_group_assignment_grade_and_persistent_summary`, `test_api_report::test_finish_devuelve_el_mismo_reporte` y 46 más | cubierta |
| T02 | PRESENTACION | EXAMENES | `request_lab | request_radiology | request_specialist` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_direct_dialogue::test_physical_exam_phrase_does_not_steal_a_specific_electrocardiogram_request`, `test_direct_dialogue::test_single_exam_with_an_incidental_word_of_another_category_is_not_clarified` y 35 más | cubierta |
| T03 | PRESENTACION | HIPOTESIS | `propose_hypothesis` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_api_report::test_cerrar_desde_la_fase_de_hipotesis_finaliza_la_consulta`, `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_hypothesis-presentacion]` | cubierta |
| T04 | PRESENTACION | DIAGNOSTICO | `propose_diagnosis | propose_treatment` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_diagnosis-presentacion]`, `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_treatment-presentacion]` | cubierta |
| T05 | PRESENTACION | CIERRE | `finish` | [target == CIERRE] | state_machine: 56→57 | no | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[finish-presentacion]` | cubierta |
| T06 | ANAMNESIS | ANAMNESIS | `ask_patient | ask_assistant | examine` | [orden(destino) ≤ orden(actual)] | state_machine: 59 | sí | `test_api_sma::test_five_agents_in_one_star_session_with_traceable_evidence`, `test_direct_dialogue::test_direct_dialogue_ten_turns_have_only_student_and_responding_agent` y 4 más | cubierta |
| T07 | ANAMNESIS | EXAMENES | `request_lab | request_radiology | request_specialist` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_api_sma::test_five_agents_in_one_star_session_with_traceable_evidence`, `test_direct_dialogue::test_direct_dialogue_ten_turns_have_only_student_and_responding_agent` y 6 más | cubierta |
| T08 | ANAMNESIS | HIPOTESIS | `propose_hypothesis` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_hypothesis-anamnesis]` | cubierta |
| T09 | ANAMNESIS | DIAGNOSTICO | `propose_diagnosis | propose_treatment` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_diagnosis-anamnesis]`, `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_treatment-anamnesis]` | cubierta |
| T10 | ANAMNESIS | CIERRE | `finish` | [target == CIERRE] | state_machine: 56→57 | no | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[finish-anamnesis]` | cubierta |
| T11 | EXAMENES | EXAMENES | `ask_patient | request_lab | request_radiology | request_specialist | ask_assistant | examine` | [orden(destino) ≤ orden(actual)] | state_machine: 59 | sí | `test_api_sma::test_five_agents_in_one_star_session_with_traceable_evidence`, `test_direct_dialogue::test_direct_dialogue_ten_turns_have_only_student_and_responding_agent` y 14 más | cubierta |
| T12 | EXAMENES | HIPOTESIS | `propose_hypothesis` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_hypothesis-examenes]`, `test_state_machine::test_state_machine_tracks_progress_without_forcing_agent_pipeline` | cubierta |
| T13 | EXAMENES | DIAGNOSTICO | `propose_diagnosis | propose_treatment` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_hu007_report::test_01_a_obtiene_reporte`, `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_diagnosis-examenes]` y 1 más | cubierta |
| T14 | EXAMENES | CIERRE | `finish` | [target == CIERRE] | state_machine: 56→57 | no | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[finish-examenes]` | cubierta |
| T15 | HIPOTESIS | HIPOTESIS | `ask_patient | request_lab | request_radiology | request_specialist | ask_assistant | examine | propose_hypothesis` | [orden(destino) ≤ orden(actual)] | state_machine: 59 | sí | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[ask_assistant-hipotesis]`, `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[ask_patient-hipotesis]` y 5 más | cubierta |
| T16 | HIPOTESIS | DIAGNOSTICO | `propose_diagnosis | propose_treatment` | [orden(destino) > orden(actual)] | state_machine: 59 | sí | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_diagnosis-hipotesis]`, `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[propose_treatment-hipotesis]` | cubierta |
| T17 | HIPOTESIS | CIERRE | `finish` | [target == CIERRE] | state_machine: 56→57 | no | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[finish-hipotesis]` | cubierta |
| T18 | DIAGNOSTICO | DIAGNOSTICO | `ask_patient | request_lab | request_radiology | request_specialist | ask_assistant | examine | propose_hypothesis | propose_diagnosis | propose_treatment` | [orden(destino) ≤ orden(actual)] | state_machine: 59 | sí | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[ask_assistant-diagnostico]`, `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[ask_patient-diagnostico]` y 7 más | cubierta |
| T19 | DIAGNOSTICO | CIERRE | `finish` | [target == CIERRE] | state_machine: 56→57 | no | `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[finish-diagnostico]` | cubierta |
| T20 | CIERRE | CIERRE | `ask_patient | request_lab | request_radiology | request_specialist | ask_assistant | examine | propose_hypothesis | propose_diagnosis | propose_treatment | finish` | [current == CIERRE] | state_machine: 54→55 | sí | `test_direct_dialogue::test_closing_phase_can_continue_consultation_until_explicit_finalization`, `test_state_machine::test_closing_phase_allows_consultation_intents_without_reopening_or_regressing` y 10 más | cubierta |
| T21 | FINALIZADA | FINALIZADA | `ask_patient | request_lab | request_radiology | request_specialist | ask_assistant | examine | propose_hypothesis | propose_diagnosis | propose_treatment | finish` | [current == FINALIZADA] | state_machine: 51→52 | sí | `test_state_machine::test_closing_phase_allows_consultation_intents_without_reopening_or_regressing`, `test_state_machine::test_every_phase_and_intent_follows_the_state_graph[ask_assistant-finalizada]` y 9 más | cubierta |
| T22 | PRESENTACION | FINALIZADA | `POST /finish` | / evaluar consulta | orchestration: 261 | sí | `test_groups::test_closed_assignment_blocks_new_start_and_allows_started_delivery`, `test_groups::test_concurrent_finish_keeps_first_result_and_late_turn_cannot_reopen` y 22 más | cubierta |
| T23 | ANAMNESIS | FINALIZADA | `POST /finish` | / evaluar consulta | orchestration: 261 | sí | `test_groups::test_complete_group_assignment_grade_and_persistent_summary`, `test_api_report::test_finish_devuelve_el_mismo_reporte` y 10 más | cubierta |
| T24 | EXAMENES | FINALIZADA | `POST /finish` | / evaluar consulta | orchestration: 261 | sí | `test_api_sma::test_five_agents_in_one_star_session_with_traceable_evidence`, `test_ta011_session_authz::test_06_a_cierra_sa` y 1 más | cubierta |
| T25 | HIPOTESIS | FINALIZADA | `POST /finish` | / evaluar consulta | orchestration: 261 | sí | `test_api_report::test_cerrar_desde_la_fase_de_hipotesis_finaliza_la_consulta` | cubierta |
| T26 | DIAGNOSTICO | FINALIZADA | `POST /finish` | / evaluar consulta | orchestration: 261 | sí | `test_hu007_report::test_01_a_obtiene_reporte` | cubierta |
| T27 | CIERRE | FINALIZADA | `POST /finish` | / evaluar consulta | orchestration: 261 | sí | `test_direct_dialogue::test_closing_phase_can_continue_consultation_until_explicit_finalization` | cubierta |
| T28 | FINALIZADA | FINALIZADA | `POST /finish (repetido)` | [ya evaluada] | orchestration: 249→250 | sí | `test_groups::test_complete_group_assignment_grade_and_persistent_summary`, `test_groups::test_concurrent_finish_keeps_first_result_and_late_turn_cannot_reopen` y 6 más | cubierta |

Entradas no válidas en advance() (líneas 47–50, ValueError, no son transiciones): `test_state_machine::test_unknown_phase_or_intent_is_rejected_with_a_clear_error`.
Mensaje sobre una consulta FINALIZADA (orchestration/service.py: 134, se rechaza sin cambiar la fase): `test_ta011_session_authz::test_30_mensaje_cerrada`, `test_ta011_session_authz::test_37_errores_limpios`.

Transiciones cubiertas por pruebas: 29 de 29.

### Lectura

- **Las 29 transiciones están cubiertas.** En la primera traza (16/12/2026, mañana) solo 16 de 29 tenían una prueba que las disparara: faltaban el arco 56→57 (intención `finish` desde una fase clínica: T05, T10, T14, T17 y T19), siete transiciones que decide la línea 59 (T03, T04, T08, T09, T15, T16 y T18) y el cierre desde HIPOTESIS (T25).
- **Pruebas agregadas para cerrarlas:** `tests/unit/test_state_machine.py::test_every_phase_and_intent_follows_the_state_graph` recorre las 70 combinaciones de fase × intención contra un oráculo escrito a mano (no derivado del código), y `tests/integration/test_api_report.py::test_cerrar_desde_la_fase_de_hipotesis_finaliza_la_consulta` cubre T25 por la API.
- **Cobertura de línea no equivale a cobertura de transiciones.** Antes de esas pruebas, la línea 59 ya figuraba como ejecutada aunque 7 de las 14 transiciones que decide no se probaban. Por eso esta batería informa el grafo además del porcentaje de líneas.

### Grafo del orquestador (LangGraph)

La fase anterior se actualiza dentro de un grafo distinto: el `StateGraph` de LangGraph que procesa **un turno** en topología estrella. Se obtuvo compilando el grafo real (`StarGraphOrchestrator._build()`) y leyendo sus nodos y aristas con `get_graph()`, sin llamar a ningún servicio.

![Grafo LangGraph de un turno](resultados/grafo_orquestador.png)

`START → orchestrator` (el router clasifica la intención y `advance()` calcula la nueva fase) `→` uno de los cinco agentes hoja según `active_agent` (arista condicional) `→ central_finalize → END`.

### Archivos

| Archivo | Contenido |
|:--|:--|
| [`grafo_estados.png`](resultados/grafo_estados.png) | Diagrama UML de la máquina de estados (200 ppp) |
| [`grafo_orquestador.png`](resultados/grafo_orquestador.png) | Grafo LangGraph de un turno (200 ppp) |
| [`grafo_estados_transiciones.csv`](resultados/grafo_estados_transiciones.csv) | Transiciones con guarda, líneas, cobertura y lista completa de pruebas |
| [`grafo_estados_transiciones.md`](resultados/grafo_estados_transiciones.md) | La tabla de arriba |
| [`grafo_estados_traza.json`](resultados/grafo_estados_traza.json) | Traza: prueba, origen, intención y destino de cada llamada |
| [`codigo/grafo_estados.py`](codigo/grafo_estados.py) | Script que genera todo lo anterior |

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
