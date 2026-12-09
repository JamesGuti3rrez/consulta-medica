# Validación del sistema

> **Paciente Virtual Adaptativo · Sprint 3**
> Catálogo de pruebas, ejecución y evidencia técnica

Esta sección reúne las ocho baterías acordadas para validar la aplicación. Cada ficha explica el propósito de la prueba, apunta al código que la ejecuta y enlaza el informe detallado y las evidencias disponibles. Los archivos de resultados conservan la fecha de la corrida a la que pertenecen.

## Panel de pruebas

| Batería | Enfoque | Código y evidencia | Informe |
|:--|:--|:--|:--|
| [01 · Funcional](sprint3/01-funcional.md) | Criterios y recorridos clínicos | Motor clínico y suites de aceptación | [PDF](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/01_Prueba_funcional_Sprint3.pdf) |
| [02 · Unitaria](sprint3/02-unitaria.md) | Funciones y reglas aisladas | pytest y pruebas frontend | [PDF](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/02_Prueba_unitaria_Sprint3.pdf) |
| [03 · Caja negra](sprint3/03-caja-negra.md) | Comportamiento observable desde UI y API | Playwright y escenarios HTTP | [PDF](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/03_Prueba_caja_negra_Sprint3.pdf) |
| [04 · Caja blanca](sprint3/04-caja-blanca.md) | Estructura interna y cobertura | pytest-cov y mapa de módulos | [PDF](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/04_Prueba_caja_blanca_Sprint3.pdf) |
| [05 · Integración](sprint3/05-integracion.md) | Comunicación entre API, servicios y persistencia | API con almacenes de prueba | [PDF](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/05_Prueba_integracion_Sprint3.pdf) |
| [06 · Agentes](sprint3/06-agentes.md) | Enrutamiento, evidencia, seguridad y calidad de respuestas | Evaluación agéntica con Groq/LangSmith | [PDF](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/06_Prueba_agentes_Sprint3.pdf) |
| [07 · Carga](sprint3/07-carga.md) | Latencia, caudal y errores bajo concurrencia | Arnés TA-024 | [PDF](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/07_Prueba_carga_Sprint3.pdf) |
| [08 · Humo](sprint3/08-humo.md) | Disponibilidad del recorrido esencial tras el arranque | API y navegador Chromium | [PDF](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/08_Prueba_humo_Sprint3.pdf) |

Las versiones editables en Word están en [Documentos Individuales](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/). La carpeta [Evidencias de carga y humo](../Entregables/Casos_de_Prueba_Seis_Baterias/Evidencias/Carga_y_Humo_20261202/) conserva salidas, gráficos, datos y capturas de esas ejecuciones.

## Resultados destacados

Las siguientes cifras son transcripciones de ejecuciones identificadas en sus archivos, no garantías sobre futuras corridas:

| Ejecución | Resultado registrado |
|:--|:--|
| Pruebas por tipo · 27 nov 2026 | Unitarias 429/429; integración 216/216; funcionales 325/325; caja negra 41/42; E2E 28/28; agentes 95/100. |
| Humo · 2 dic 2026 | Rutas de API y recorrido de navegador aprobados en el perfil local registrado. |
| Carga · 2 dic 2026 | 225/225 turnos HTTP exitosos en concurrencias 1, 2, 4 y 8; cero errores observados en esa corrida. |
| Cobertura · 9 dic 2026 | 901 aprobadas, 6 omitidas, 3 deseleccionadas; 0 fallas. Cobertura de líneas: 82.4 %. |
| Humo local · 9 dic 2026 | 11/11 comprobaciones aprobadas; perfil local/memoria, sin Groq ni Supabase. |

La prueba de caja negra conserva una condición fallida en el resumen del 27 de noviembre; la evaluación agéntica conserva cinco resultados no aprobados. Consulta sus fichas y archivos de salida antes de interpretar los porcentajes.

Los resultados repetibles más recientes están en [reporte de cobertura](42_cobertura/resultados/20261209_164541/matriz_modulos.json), [gráfico por módulo](42_cobertura/resultados/20261209_164541/G13_cobertura_por_modulo.png), [salida JUnit](42_cobertura/resultados/20261209_164541/junit.xml), [reporte de humo](48_humo/resultados/20261209T215022Z/resultado_humo.json) y [captura local](48_humo/resultados/20261209T215022Z/portada.png).

### Cobertura del backend

![Cobertura de líneas por módulo, ejecución del 9 de diciembre de 2026](42_cobertura/resultados/20261209_164541/G13_cobertura_por_modulo.png)

### Vista rápida de carga

![Latencia por concurrencia medida en la ejecución de carga del 2 de diciembre de 2026](../Entregables/Casos_de_Prueba_Seis_Baterias/Evidencias/Carga_y_Humo_20261202/Graficos/G01_latencia_por_concurrencia.png)

### Vista rápida de humo

![Diagrama del recorrido de humo del 2 de diciembre de 2026](../Entregables/Casos_de_Prueba_Seis_Baterias/Evidencias/Carga_y_Humo_20261202/Graficos/Diagrama_humo.png)

## Cómo recorrer esta sección

```mermaid
flowchart LR
    A[Elegir batería] --> B[Leer alcance y supuestos]
    B --> C[Revisar código o comando]
    C --> D[Consultar salida de ejecución]
    D --> E[Ver informe PDF o DOCX]
```

Desde la raíz del repositorio, con Node instalado y el entorno Python preparado:

```powershell
# Suite general del backend
npm run test:cases

# Cobertura reproducible con matriz y gráfico
npm run test:coverage

# Humo local: backend aislado, API y Chromium
npm run test:smoke

# Baterías que consolida el corredor por tipo
backend\.venv\Scripts\python.exe pruebas\46_pruebas_por_tipo\correr_por_tipo.py unitarias integracion funcionales
```

Las pruebas de caja negra, cobertura, agentes, E2E, carga y humo tienen arneses o evidencias propios. Cada ficha indica sus requisitos; algunas pruebas remotas requieren `.env`, acceso a Supabase, Groq o LangSmith. No compartas los valores de ese archivo.

## Mapa del repositorio

| Ubicación | Contenido |
|:--|:--|
| [`backend/tests`](../backend/tests/) | Suites del backend agrupadas por módulo y propósito. |
| [`pruebas/38_ta024_metricas`](38_ta024_metricas/) | Scripts de latencia, carga, voz, Lighthouse y generación de gráficos. |
| [`pruebas/42`–`47`](.) | Cobertura, caja negra, agentes, consolidación por tipo y recorridos E2E. |
| [`Entregables/Casos_de_Prueba_Seis_Baterias`](../Entregables/Casos_de_Prueba_Seis_Baterias/) | Informes de entrega y evidencia fechada de ejecución. |

Para el inventario histórico de validaciones del Sprint 1, consulta el [README de pruebas](README.md). La batería E2E es evidencia complementaria del recorrido integrado de la aplicación y se documenta junto a caja negra y humo.
