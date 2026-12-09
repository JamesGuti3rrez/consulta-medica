# Prueba de caja blanca

> **04 · ESTRUCTURA INTERNA** · [← Volver al catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md)

## Propósito

Inspeccionar cobertura y distribución de ejecución dentro de los módulos para orientar regresiones y detectar áreas poco ejercitadas.

## Qué cubre

- Cobertura de líneas y módulos del backend.
- Módulos con cobertura alta o baja.
- Exportación de la matriz y salida de pytest.

## Código y ejecución

El arnés pruebas/42_cobertura/correr_cobertura.py ejecuta las suites del backend con pytest-cov y genera artefactos fechados, matriz por módulo y gráfico.

~~~powershell
npm run test:coverage
~~~

## Resultado documentado

La corrida local del 9 dic 2026 ejecutó 907 pruebas: 901 aprobadas, 6 omitidas, 3 deseleccionadas y 0 fallas. La cobertura de líneas del backend fue 82.4 % (4,951 de 6,007 sentencias). Cada corrida crea una carpeta fechada con JSON de cobertura, HTML local, JUnit, salida de consola y matriz por módulo. El HTML queda disponible en la máquina que ejecuta las pruebas; se conservan en Git el JSON, JUnit, CSV, gráfico y consola. El reporte del 25 nov se mantiene como referencia histórica.

![Cobertura por módulo, ejecución del 9 de diciembre de 2026](../42_cobertura/resultados/20261209_164541/G13_cobertura_por_modulo.png)

## Informe y evidencia

- [Informe PDF](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/04_Prueba_caja_blanca_Validacion_final.pdf)
- [Informe editable DOCX](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/04_Prueba_caja_blanca_Validacion_final.docx)
- [Transcripción de ejecución](../42_cobertura/ejecucion_20261125.txt)
- [Matriz de módulos CSV](../42_cobertura/matriz_modulos.csv)
- [Generador de matriz](../42_cobertura/matriz_modulos.py)
- [Ejecutor de cobertura](../42_cobertura/correr_cobertura.py)
- [Resumen JSON de la corrida actual](../42_cobertura/resultados/20261209_164541/matriz_modulos.json)
- [Salida de pytest](../42_cobertura/resultados/20261209_164541/pytest.txt)
- [JUnit de la corrida](../42_cobertura/resultados/20261209_164541/junit.xml)

## Alcance y mejora pendiente

El HTML y la cobertura se producen para todas las pruebas encontradas bajo backend/tests. Lee las métricas junto con las fallas registradas y no como aprobación funcional por sí sola.

---

[← Catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md) · [Histórico de pruebas](../README.md)
