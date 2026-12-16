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
| Fecha de la corrida | 16/12/2026, 16:18–16:21 (hora de Perú), commit `aa4d695` |
| Ejecutada por | Rodrigo Nicolás Flores Álvarez, en Windows 10 Pro (i5-10400, 23,8 GB de RAM), Python 3.13.7, Node 22.19.0 |
| Duración | 62,95 s |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend/.venv/Scripts/python.exe pruebas/46_pruebas_por_tipo/correr_por_tipo.py integracion
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Pruebas ejecutadas | 217 |
| Aprobadas | 217 (100 %) |
| Fallidas | 0 |

### Archivos de resultado

Corrida oficial del 16/12/2026 (commit `aa4d695`), en [`resultados/20261216/`](resultados/20261216/). 

| Archivo | Contenido |
|:--|:--|
| [`integracion.csv`](resultados/20261216/integracion.csv) | Una fila por prueba: módulo, resultado y duración |
| [`integracion.json`](resultados/20261216/integracion.json) | Lo mismo en JSON |
| [`integracion_junit.xml`](resultados/20261216/integracion_junit.xml) | Salida JUnit de pytest |
| [`integracion_pytest.txt`](resultados/20261216/integracion_pytest.txt) | Salida de consola de pytest |
| [`consola_por_tipo.txt`](resultados/20261216/consola_por_tipo.txt) | Resumen del ejecutor por tipo |
| [`ejecucion.txt`](resultados/20261216/ejecucion.txt) | Fecha, ejecutor, commit y equipo |

Los archivos sueltos en `resultados/` son de la corrida anterior y se conservan como antecedente.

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

## Endpoints probados

La API tiene **41 operaciones**: 40 endpoints con nombre más la ruta comodín `/api/{rest:path}`, que responde 404 a cualquier otra ruta `/api/`. Se enumeraron importando la aplicación FastAPI real (`backend/server/main.py`). La autenticación o el rol se deduce de las dependencias de cada ruta (`authorize_session`, `require_staff`, `current_user`, `require_internal_token`, etc.).

Para saber qué prueba ejercita cada endpoint no se buscaron cadenas en el código: se corrió `backend/tests` registrando cada petición que llega a una ruta, con la prueba que la hizo y el código HTTP devuelto. Se considera de integración lo que viene de `backend/tests/integration` y `backend/tests/groups`, igual que en esta batería. Lo que ejercitan otras suites se informa aparte.

**Resultado: 32 de 41 endpoints están cubiertos por la batería de integración.** Los 9 restantes sí se prueban en otras suites (seguridad, unitarias o `sprint2`), como se detalla al final de la tabla.

| Método | Ruta | Descripción breve | Autenticación/rol | Prueba(s) de integración que lo cubren | Códigos HTTP | Estado |
|:--|:--|:--|:--|:--|:--|:--|
| GET | `/api/ai/status` | Estado del SMA: proveedor LLM, RAG y almacenes configurados | Pública | `test_api_sma::test_five_agents_in_one_star_session_with_traceable_evidence` | 200 | cubierto |
| POST | `/api/ai/sessions` | Inicia una consulta con un caso (alumno o invitado con credencial de capacidad) | Pública; Bearer opcional (si viene, la sesión queda a nombre del alumno) | `test_api_report::test_cerrar_dos_veces_no_cambia_la_propuesta`, `test_api_report::test_finish_devuelve_el_mismo_reporte`, `test_api_report::test_reporte_ajeno_e_inexistente` y 44 más | 200, 503 | cubierto |
| GET | `/api/ai/sessions` | Lista las consultas abiertas del alumno para reanudarlas (HU-009) | Alumno autenticado (Bearer) | `test_hu009_resume::test_list_and_restore_are_limited_to_the_owner_and_open_individual_sessions` | 200 | cubierto |
| GET | `/api/ai/sessions/{session_id}` | Estado público de una consulta | Dueño de la sesión: Bearer del alumno o X-Session-Token del invitado | `test_api_sma::test_five_agents_in_one_star_session_with_traceable_evidence`, `test_groups::test_client_cannot_set_owner_grade_or_reveal_reference_in_title`, `test_groups::test_new_member_receives_open_assignment_and_removed_member_loses_all_session_routes` | 200, 404 | cubierto |
| GET | `/api/ai/sessions/{session_id}/restore` | Reanuda una consulta abierta: turnos, evidencias e hipótesis | Dueño de la sesión: Bearer del alumno o X-Session-Token del invitado | `test_hu009_resume::test_finalized_session_cannot_be_restored_or_updated`, `test_hu009_resume::test_list_and_restore_are_limited_to_the_owner_and_open_individual_sessions`, `test_hu009_resume::test_restore_includes_turns_revealed_evidence_and_saved_hypotheses` | 200, 404, 409 | cubierto |
| PATCH | `/api/ai/sessions/{session_id}/progress` | Guarda las hipótesis de trabajo del alumno | Dueño de la sesión: Bearer del alumno o X-Session-Token del invitado | `test_hu009_resume::test_another_student_cannot_overwrite_the_saved_hypotheses`, `test_hu009_resume::test_finalized_session_cannot_be_restored_or_updated`, `test_hu009_resume::test_restore_includes_turns_revealed_evidence_and_saved_hypotheses` | 200, 404, 409 | cubierto |
| POST | `/api/ai/sessions/{session_id}/message` | Envía un turno; el orquestador lo deriva a un agente | Dueño de la sesión: Bearer del alumno o X-Session-Token del invitado | `test_api_report::test_finish_devuelve_el_mismo_reporte`, `test_api_sma::test_finish_saves_the_attempt_only_for_a_signed_in_student`, `test_api_sma::test_finish_without_session_or_with_a_forged_token_saves_nothing` y 33 más | 200, 404, 503 | cubierto |
| GET | `/api/ai/sessions/{session_id}/events` | Eventos de la consulta (inicio, turnos, cierre) | Dueño de la sesión: Bearer del alumno o X-Session-Token del invitado | `test_api_sma::test_five_agents_in_one_star_session_with_traceable_evidence`, `test_api_sma::test_session_survives_across_instances_with_supabase_store`, `test_direct_dialogue::test_direct_dialogue_ten_turns_have_only_student_and_responding_agent` y 7 más | 200, 404 | cubierto |
| POST | `/api/ai/sessions/{session_id}/finish` | Registra el diagnóstico final, evalúa y cierra (HU-006) | Dueño de la sesión: Bearer del alumno o X-Session-Token del invitado | `test_api_report::test_cerrar_dos_veces_no_cambia_la_propuesta`, `test_api_report::test_finish_devuelve_el_mismo_reporte`, `test_api_report::test_reporte_ajeno_e_inexistente` y 19 más | 200, 401, 404, 422, 503 | cubierto |
| GET | `/api/ai/sessions/{session_id}/report` | Reporte final de una consulta cerrada (HU-007) | Dueño de la sesión: Bearer del alumno o X-Session-Token del invitado | `test_api_report::test_finish_devuelve_el_mismo_reporte`, `test_api_report::test_reporte_ajeno_e_inexistente`, `test_api_report::test_reporte_de_consulta_sin_propuesta_guardada` y 2 más | 200, 401, 404, 409 | cubierto |
| GET | `/api/v1/rag/health` | Salud del servicio RAG | Pública | `test_unified_sma_rag::test_rag_routes_are_exposed_by_same_fastapi_app` | 200 | cubierto |
| POST | `/api/v1/rag/reload` | Recarga el índice del RAG | Token de servicio (X-RAG-Token); sin RAG_HTTP_TOKEN responde 404 | — | — | **no cubierto** |
| POST | `/api/v1/rag/evidence/search` | Busca evidencia del caso dentro de los IDs autorizados | Token de servicio (X-RAG-Token); sin RAG_HTTP_TOKEN responde 404 | — | — | **no cubierto** |
| POST | `/api/v1/rag/cases/search` | Busca casos similares | Token de servicio (X-RAG-Token); sin RAG_HTTP_TOKEN responde 404 | — | — | **no cubierto** |
| POST | `/api/v1/rag/knowledge/search` | Busca en la base de conocimiento médico | Token de servicio (X-RAG-Token); sin RAG_HTTP_TOKEN responde 404 | — | — | **no cubierto** |
| GET | `/api/docente/sesion` | Usuario y rol de la sesión del panel docente | Usuario autenticado (Bearer) | `test_teaching_api::test_session_reports_verified_role_and_rejects_expired_session` | 200, 401 | cubierto |
| GET | `/api/docente/casos` | Catálogo de casos para el docente | Profesor o administrativo (Bearer de Supabase + rol) | `test_teaching_api::test_staff_sees_all_specialties_and_private_diagnosis`, `test_teaching_api::test_student_and_guest_cannot_access_private_teacher_data` | 200, 401, 403 | cubierto |
| GET | `/api/docente/casos/{case_id}` | Detalle completo de un caso (incluye referencia) | Profesor o administrativo (Bearer de Supabase + rol) | `test_teaching_api::test_detail_reports_missing_index_instead_of_claiming_complete`, `test_teaching_api::test_student_and_guest_cannot_access_private_teacher_data` | 200, 401, 403 | cubierto |
| POST | `/api/docente/consistencia` | Revisa la consistencia clínica de un caso propuesto | Profesor o administrativo (Bearer de Supabase + rol) | — | — | **no cubierto** |
| GET | `/api/docente/plantilla` | Descarga la plantilla de importación (JSON o XLSX) | Profesor o administrativo (Bearer de Supabase + rol) | `test_teaching_api::test_student_and_guest_cannot_access_private_teacher_data`, `test_teaching_api::test_template_round_trip_validates_without_writes` | 200, 401, 403 | cubierto |
| POST | `/api/docente/importaciones/validar` | Valida un archivo de casos antes de publicarlo | Profesor o administrativo (Bearer de Supabase + rol) | `test_teaching_api::test_bad_documents_do_not_write`, `test_teaching_api::test_oversized_upload_is_rejected`, `test_teaching_api::test_student_and_guest_cannot_access_private_teacher_data` y 1 más | 200, 401, 403, 413, 422 | cubierto |
| POST | `/api/docente/importaciones` | Publica los casos validados | Profesor o administrativo (Bearer de Supabase + rol) | `test_teaching_api::test_invalid_batch_is_fully_rejected_and_duplicate_ids_are_reported`, `test_teaching_api::test_missing_rpc_has_actionable_safe_error`, `test_teaching_api::test_publish_conflicting_case_is_rejected_before_any_write` y 2 más | 200, 401, 403, 422, 503 | cubierto |
| POST | `/api/docente/rag/sincronizar` | Sincroniza todos los casos con el índice RAG | Profesor o administrativo (Bearer de Supabase + rol) | `test_teaching_api::test_bulk_sync_empty_catalog_does_not_write`, `test_teaching_api::test_bulk_sync_rebuilds_all_specialties_without_modifying_cases`, `test_teaching_api::test_bulk_sync_validates_entire_catalog_before_writing` y 1 más | 200, 401, 403, 422 | cubierto |
| POST | `/api/docente/casos/{case_id}/probar-rag` | Prueba una búsqueda RAG sobre un caso | Profesor o administrativo (Bearer de Supabase + rol) | `test_teaching_api::test_probe_uses_disclosure_before_pgvector_search`, `test_teaching_api::test_student_and_guest_cannot_access_private_teacher_data` | 200, 401, 403 | cubierto |
| GET | `/api/voz/estado` | Indica si la voz neuronal está activa | Pública | `test_api_voice::test_status_reports_whether_the_voice_is_on` | 200 | cubierto |
| GET | `/api/voz` | Sintetiza voz (audio/mpeg) para un personaje | Pública | `test_api_voice::test_empty_or_too_long_text_is_rejected`, `test_api_voice::test_failure_before_the_first_chunk_answers_502`, `test_api_voice::test_missing_library_answers_503` y 5 más | 200, 422, 502, 503 | cubierto |
| GET | `/api/grupos/doctor` | Grupos del docente | Profesor o administrativo (Bearer de Supabase + rol) | `test_groups::test_concurrent_group_creations_have_one_winner`, `test_groups::test_empty_groups_are_listed_without_creating_another_group`, `test_groups::test_group_name_unique_on_create_and_edit_ignoring_case_and_whitespace` y 1 más | 200, 401, 403 | cubierto |
| POST | `/api/grupos/doctor` | Crea un grupo (HU-014) | Profesor o administrativo (Bearer de Supabase + rol) | `test_groups::test_client_cannot_set_owner_grade_or_reveal_reference_in_title`, `test_groups::test_closed_assignment_blocks_new_start_and_allows_started_delivery`, `test_groups::test_complete_group_assignment_grade_and_persistent_summary` y 9 más | 201, 401, 403, 409, 422 | cubierto |
| GET | `/api/grupos/doctor/{group_id}` | Detalle de un grupo: miembros, actividades y resultados | Profesor o administrativo (Bearer de Supabase + rol) | `test_groups::test_client_cannot_set_owner_grade_or_reveal_reference_in_title`, `test_groups::test_complete_group_assignment_grade_and_persistent_summary`, `test_groups::test_enrollment_is_unique_and_accepts_only_registered_student` y 2 más | 200, 404 | cubierto |
| PATCH | `/api/grupos/doctor/{group_id}` | Edita nombre o descripción del grupo | Profesor o administrativo (Bearer de Supabase + rol) | `test_groups::test_group_name_unique_on_create_and_edit_ignoring_case_and_whitespace`, `test_groups::test_other_doctor_cannot_read_edit_enroll_assign_or_close` | 200, 404, 409 | cubierto |
| POST | `/api/grupos/doctor/{group_id}/miembros` | Inscribe a un alumno registrado | Profesor o administrativo (Bearer de Supabase + rol) | `test_groups::test_client_cannot_set_owner_grade_or_reveal_reference_in_title`, `test_groups::test_closed_assignment_blocks_new_start_and_allows_started_delivery`, `test_groups::test_complete_group_assignment_grade_and_persistent_summary` y 5 más | 200, 404 | cubierto |
| DELETE | `/api/grupos/doctor/{group_id}/miembros/{student_id}` | Retira a un alumno del grupo | Profesor o administrativo (Bearer de Supabase + rol) | `test_groups::test_new_member_receives_open_assignment_and_removed_member_loses_all_session_routes` | 200 | cubierto |
| POST | `/api/grupos/doctor/{group_id}/actividades` | Asigna un caso como actividad del grupo | Profesor o administrativo (Bearer de Supabase + rol) | `test_groups::test_client_cannot_set_owner_grade_or_reveal_reference_in_title`, `test_groups::test_closed_assignment_blocks_new_start_and_allows_started_delivery`, `test_groups::test_complete_group_assignment_grade_and_persistent_summary` y 4 más | 201, 404, 422 | cubierto |
| PATCH | `/api/grupos/doctor/actividades/{assignment_id}` | Cierra o reabre una actividad | Profesor o administrativo (Bearer de Supabase + rol) | `test_groups::test_closed_assignment_blocks_new_start_and_allows_started_delivery`, `test_groups::test_other_doctor_cannot_read_edit_enroll_assign_or_close` | 200, 404 | cubierto |
| GET | `/api/grupos/mios` | Grupos y actividades del alumno | Usuario autenticado (Bearer) | `test_groups::test_new_member_receives_open_assignment_and_removed_member_loses_all_session_routes` | 200 | cubierto |
| GET | `/api/grupos/actividades/{assignment_id}` | Detalle de una actividad para el alumno | Usuario autenticado (Bearer) | `test_groups::test_unassigned_user_and_guest_cannot_open_activity` | 401, 404 | cubierto |
| POST | `/api/grupos/actividades/{assignment_id}/iniciar` | Inicia (o retoma) la consulta de una actividad | Usuario autenticado (Bearer) | `test_groups::test_client_cannot_set_owner_grade_or_reveal_reference_in_title`, `test_groups::test_closed_assignment_blocks_new_start_and_allows_started_delivery`, `test_groups::test_complete_group_assignment_grade_and_persistent_summary` y 3 más | 200, 401, 404 | cubierto |
| GET | `/api/caso` | Caso curado al azar (filtrable por especialidad) | Pública | — | — | **no cubierto** |
| GET | `/api/status` | Estado general del servidor | Pública | — | — | **no cubierto** |
| GET | `/api/config` | Configuración pública del navegador (clave pública de Supabase) | Pública | — | — | **no cubierto** |
| DELETE/GET/PATCH/POST/PUT | `/api/{rest:path}` | Ruta comodín: responde 404 a cualquier otra ruta /api/ | Pública | — | — | **no cubierto** |

Endpoints sin prueba de integración y dónde se prueban en otras suites:

- POST `/api/v1/rag/reload`: `test_rag_http_requires_token::test_evidence_search_rejects_missing_or_wrong_token`
- POST `/api/v1/rag/evidence/search`: `test_rag_http_requires_token::test_evidence_search_is_not_served_without_configured_token`, `test_rag_http_requires_token::test_evidence_search_rejects_missing_or_wrong_token`, `test_rag_runtime::test_http_contract_matches_multiagent_http_retriever`
- POST `/api/v1/rag/cases/search`: `test_rag_http_requires_token::test_evidence_search_rejects_missing_or_wrong_token`
- POST `/api/v1/rag/knowledge/search`: `test_rag_http_requires_token::test_evidence_search_rejects_missing_or_wrong_token`
- POST `/api/docente/consistencia`: `test_ta027::test_consistency_report_is_available_only_to_staff`
- GET `/api/caso`: `test_case_catalog_api::test_another_case_of_the_same_specialty_skips_the_ones_already_seen`, `test_case_catalog_api::test_case_can_be_chosen_by_id_for_testing`, `test_case_catalog_api::test_case_endpoint_filters_by_specialty` y 5 más
- GET `/api/status`: `test_case_catalog_api::test_status_reports_cases_by_specialty`, `test_case_catalog_api::test_status_reports_curated_catalog`, `test_supabase_cases::test_api_returns_503_on_remote_failure` y 1 más
- GET `/api/config`: `test_case_catalog_api::test_config_tells_the_browser_whether_student_history_is_on`
- DELETE/GET/PATCH/POST/PUT `/api/{rest:path}`: `test_ta011_session_authz::test_05_registrar_evento_no_existe`, `test_ta011_session_authz::test_29_ids_raros`, `test_ta011_session_authz::test_31_evento_cerrada` y 1 más

Para regenerar la tabla, desde la raíz del repositorio:

~~~powershell
backend/.venv/Scripts/python.exe pruebas_validacion_final/05_integracion/codigo/listar_endpoints.py
~~~

| Archivo | Contenido |
|:--|:--|
| [`endpoints.csv`](resultados/endpoints.csv) | Una fila por endpoint: método, ruta, descripción, autenticación/rol, modelo de entrada, función, todas las pruebas de integración, códigos HTTP observados, otras suites y estado |
| [`endpoints.md`](resultados/endpoints.md) | La tabla de arriba |
| [`endpoints_traza.json`](resultados/endpoints_traza.json) | Traza: prueba, método, ruta y código HTTP de cada petición |
| [`codigo/listar_endpoints.py`](codigo/listar_endpoints.py) | Script que genera todo lo anterior (`--sin-correr` reutiliza la traza) |

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
