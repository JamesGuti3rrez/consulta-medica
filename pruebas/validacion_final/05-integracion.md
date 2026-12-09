# Prueba de integración

> **05 · COMPONENTES CONECTADOS** · [← Volver al catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md)

## Propósito

Validar que componentes del sistema se coordinan correctamente en los límites de API, servicios y almacenamiento de prueba.

## Qué cubre

- Contratos de rutas y respuestas HTTP con TestClient.
- Integración de grupos y servicios relacionados.
- Interacción con stores simulados para aislar escenarios de la base productiva.

## Código y ejecución

Implementación: backend/tests/integration y backend/tests/groups.

Desde la raíz del repositorio:

~~~powershell
backend/.venv/Scripts/python.exe pruebas/46_pruebas_por_tipo/correr_por_tipo.py integracion
~~~

## Resultado documentado

La consolidación del 27 nov 2026 registra 216/216 aprobadas para las suites de integración.

## Informe y evidencia

- [Informe PDF](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/05_Prueba_integracion_Validacion_final.pdf)
- [Informe editable DOCX](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/05_Prueba_integracion_Validacion_final.docx)
- [Suites de integración](../../backend/tests/integration/)
- [Pruebas de grupos](../../backend/tests/groups/)
- [Resumen por tipo](../46_pruebas_por_tipo/resultados/resumen_por_tipo.csv)

## Alcance

La suite agrupada usa dependencias de prueba y almacenes simulados en los escenarios indicados; no afirma que cada corrida pruebe una base productiva.

---

[← Catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md) · [Histórico de pruebas](../README.md)
