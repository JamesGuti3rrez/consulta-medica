# Prueba funcional

> **01 · COMPORTAMIENTO** · [← Volver al catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md)

## Propósito

Comprobar que los flujos cumplen los criterios de aceptación desde la perspectiva de sus funciones clínicas y educativas.

## Qué cubre

- Recorridos del motor clínico en casos curados, con verificación de roles y evidencia.
- Reglas de seguridad clínica y contraindicaciones.
- Criterios funcionales de historias de usuario cubiertos por las suites de aceptación.

## Código y ejecución

Implementación: backend/tests/sprint2, backend/tests/security, pruebas/14_motor_clinico y pruebas/39_indicadores_charter.

Desde la raíz del repositorio:

~~~powershell
backend/.venv/Scripts/python.exe pruebas/46_pruebas_por_tipo/correr_por_tipo.py funcionales
~~~

## Resultado documentado

La consolidación del 27 nov 2026 registra 325/325 aprobadas. El corredor combina suites pytest, recorrido de 43 casos, contraindicaciones y determinismo.

## Informe y evidencia

- [Informe PDF](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/01_Prueba_funcional_Validacion_final.pdf)
- [Informe editable DOCX](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/01_Prueba_funcional_Validacion_final.docx)
- [Resumen de resultados por tipo](../46_pruebas_por_tipo/resultados/resumen_por_tipo.csv)

## Alcance

El resultado corresponde a esa corrida; no representa una validación clínica por profesionales. Vuelve a ejecutar las pruebas para certificar otro commit.

---

[← Catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md) · [Histórico de pruebas](../README.md)
