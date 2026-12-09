# Prueba de agentes

> **06 · EVALUACIÓN AGÉNTICA** · [← Volver al catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md)

## Propósito

Evaluar la coordinación de agentes y la fundamentación clínica de respuestas sobre casos controlados.

## Qué cubre

- Selección del agente según intención y evidencia disponible.
- Uso autorizado de evidencia y prevención de fuga del diagnóstico.
- Recall de evidencia, latencia y tokens por consulta.

## Código y ejecución

Implementación: pruebas/44_experimento_agentes/experimento_langsmith.py con backend/evals/datasets/clinical_v1.json.

~~~powershell
backend/.venv/Scripts/python.exe pruebas/44_experimento_agentes/experimento_langsmith.py --limit 5 --local
~~~

## Resultado documentado

El resumen del 27 nov 2026 registra 95/100 aprobadas. El arnés emplea cinco evaluadores; revisa la salida de la corrida para localizar los casos no aprobados.

## Informe y evidencia

- [Informe PDF](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/06_Prueba_agentes_Validacion_final.pdf)
- [Informe editable DOCX](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/06_Prueba_agentes_Validacion_final.docx)
- [Código del experimento](../44_experimento_agentes/experimento_langsmith.py)
- [Dataset clínico](../../backend/evals/datasets/clinical_v1.json)
- [Resumen por tipo](../46_pruebas_por_tipo/resultados/resumen_por_tipo.csv)

## Requisitos y alcance

La opción --local evita registrar la corrida en LangSmith. El arnés puede invocar proveedores externos para generar respuestas y requiere la configuración correspondiente. El resumen contiene cinco evaluaciones no aprobadas.

---

[← Catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md) · [Histórico de pruebas](../README.md)
