# Prueba de caja negra

> **03 · COMPORTAMIENTO OBSERVABLE** · [← Volver al catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md)

## Propósito

Evaluar lo que una persona puede observar en la interfaz y la API, sin importar módulos internos del servidor.

## Qué cubre

- Registro, autorización y recorrido de consultas.
- Solicitud de exámenes y cierre con diagnóstico.
- Panel Doctor, grupos, asignación, voz y avatares por rol.

## Código y ejecución

Implementación: pruebas/43_caja_negra/caja_negra.cjs. Usa Playwright/Chromium y peticiones HTTP.

Desde la raíz del repositorio, con el servidor disponible:

~~~powershell
$env:BASE_URL = 'http://localhost:3000'
node pruebas/43_caja_negra/caja_negra.cjs
~~~

## Resultado documentado

El resumen del 27 nov 2026 registra 41 de 42 comprobaciones aprobadas. Revisa el informe y el resultado de esa corrida para identificar la condición restante.

## Informe y evidencia

- [Informe PDF](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/03_Prueba_caja_negra_Validacion_final.pdf)
- [Informe editable DOCX](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/03_Prueba_caja_negra_Validacion_final.docx)
- [Código de escenarios](../43_caja_negra/caja_negra.cjs)
- [Resumen por tipo](../46_pruebas_por_tipo/resultados/resumen_por_tipo.csv)

## Requisitos y alcance

Requiere Playwright y una URL de destino. El arnés usa cuentas temporales de Supabase; revisa su configuración y efectos antes de ejecutarlo. El resultado guardado no debe describirse como totalmente aprobado.

---

[← Catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md) · [Histórico de pruebas](../README.md)
