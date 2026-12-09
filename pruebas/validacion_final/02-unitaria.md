# Prueba unitaria

> **02 · UNIDADES AISLADAS** · [← Volver al catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md)

## Propósito

Verificar funciones y reglas pequeñas de forma aislada para detectar regresiones sin depender del recorrido completo.

## Qué cubre

- Transformación, validación y catálogo de casos.
- Reglas de negocio, servicios y persistencia simulada.
- Funciones de voz/avatar del frontend con node --test.

## Código y ejecución

Implementación: backend/tests/unit, pruebas seleccionadas bajo backend/tests y frontend/tests/labios.test.mjs.

Desde la raíz del repositorio:

~~~powershell
backend/.venv/Scripts/python.exe pruebas/46_pruebas_por_tipo/correr_por_tipo.py unitarias
~~~

## Resultado documentado

El resumen del 27 nov 2026 registra 429/429 aprobadas, con pytest 8.3.4 y Node --test.

## Informe y evidencia

- [Informe PDF](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/02_Prueba_unitaria_Validacion_final.pdf)
- [Informe editable DOCX](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/02_Prueba_unitaria_Validacion_final.docx)
- [Resumen de resultados por tipo](../46_pruebas_por_tipo/resultados/resumen_por_tipo.csv)

## Alcance

El total y la duración describen esa ejecución concreta. Para certificar el estado de otro commit, vuelve a ejecutar la suite.

---

[← Catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md) · [Histórico de pruebas](../README.md)
