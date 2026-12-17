# Validación del sistema

> **Paciente Virtual Adaptativo · Validación final**
> Catálogo de pruebas, ejecución y evidencia técnica

Esta sección reúne las nueve baterías acordadas para validar la aplicación. Cada prueba tiene su propia carpeta con:

- `README.md`: escenario, datos técnicos y salidas.
- `codigo/`: el código de la prueba.
- `resultados/`: los archivos de salida de la corrida.
- El informe en PDF.

Los archivos de resultados conservan la fecha de la corrida a la que pertenecen.

## Panel de pruebas

| Batería | Enfoque | Código y evidencia | Informe |
|:--|:--|:--|:--|
| [01 · Funcional](01_funcional/README.md) | Criterios y recorridos clínicos | Motor clínico y suites de aceptación; casos del Excel con Selenium y el modelo real ([17/12](01_funcional/ejecucion_excel_20261217/README.md)) | [PDF](01_funcional/01_Prueba_funcional_Validacion_final.pdf) |
| [02 · Unitaria](02_unitaria/README.md) | Funciones y reglas aisladas | pytest y pruebas frontend | [PDF](02_unitaria/02_Prueba_unitaria_Validacion_final.pdf) |
| [03 · Caja negra](03_caja_negra/README.md) | Comportamiento observable desde UI y API | Playwright y escenarios HTTP | [PDF](03_caja_negra/03_Prueba_caja_negra_Validacion_final.pdf) |
| [04 · Caja blanca](04_caja_blanca/README.md) | Estructura interna y cobertura | pytest-cov y mapa de módulos | [PDF](04_caja_blanca/04_Prueba_caja_blanca_Validacion_final.pdf) |
| [05 · Integración](05_integracion/README.md) | Comunicación entre API, servicios y persistencia | API con almacenes de prueba | [PDF](05_integracion/05_Prueba_integracion_Validacion_final.pdf) |
| [06 · Agentes](06_agentes/README.md) | Enrutamiento, evidencia, seguridad y calidad de respuestas | Evaluación agéntica con Groq/LangSmith | [PDF](06_agentes/06_Prueba_agentes_Validacion_final.pdf) |
| [07 · Carga](07_carga/README.md) | Latencia, caudal y errores bajo concurrencia | Locust contra el backend local con Groq (16/12) y arnés TA-024 | [PDF](07_carga/07_Prueba_carga_Validacion_final.pdf) |
| [08 · Humo](08_humo/README.md) | Disponibilidad del recorrido esencial tras el arranque | API y navegador Chromium | [PDF](08_humo/08_Prueba_humo_Validacion_final.pdf) |
| [09 · End to end](09_e2e/README.md) | Recorridos completos de invitado, alumno y doctor por la interfaz | Playwright (Chromium) contra el sitio publicado; Selenium con video y el modelo real ([17/12](09_e2e/selenium_20261217/README.md)) | [PDF](09_e2e/09_Prueba_e2e_Validacion_final.pdf) |

Las versiones editables en Word están en [Documentos Individuales](../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/). 

El [registro de defectos](registro_defectos/README.md) reúne los 51 defectos encontrados durante el proyecto, con su prueba de detección, severidad, estado, commit de corrección y tiempo hasta la corrección ([Excel](registro_defectos/registro_defectos.xlsx)).

## Resultados destacados

Las siguientes cifras son transcripciones de ejecuciones identificadas en sus archivos, no garantías sobre futuras corridas:

| Ejecución | Resultado registrado |
|:--|:--|
| Pruebas por tipo · 27 nov 2026 | Unitarias 429/429; integración 216/216; funcionales 325/325; caja negra 41/42; E2E 28/28; agentes 95/100. |
| Humo · 2 dic 2026 | Rutas de API y recorrido de navegador aprobados en el perfil local registrado. |
| Carga · 2 dic 2026 | 225/225 turnos HTTP exitosos en concurrencias 1, 2, 4 y 8; cero errores observados en esa corrida. |
| Carga · 9 dic 2026 | Nueva corrida local con los mismos parámetros (3 repeticiones): 225/225 turnos exitosos, 0 errores. Archivos en `07_carga/resultados/`. |
| Cobertura · 9 dic 2026 | 901 aprobadas, 6 omitidas, 3 deseleccionadas; 0 fallas. Cobertura de líneas: 82.4 %. |
| Humo local · 9 dic 2026 | 11/11 comprobaciones aprobadas; perfil local/memoria, sin Groq ni Supabase. |

La prueba de caja negra conserva una condición fallida en el resumen del 27 de noviembre; la evaluación agéntica conserva cinco resultados no aprobados. Consulta sus fichas y archivos de salida antes de interpretar los porcentajes.

Los resultados repetibles más recientes están en [reporte de cobertura](../pruebas/42_cobertura/resultados/20261209_164541/matriz_modulos.json), [gráfico por módulo](../pruebas/42_cobertura/resultados/20261209_164541/G13_cobertura_por_modulo.png), [salida JUnit](../pruebas/42_cobertura/resultados/20261209_164541/junit.xml), [reporte de humo](../pruebas/48_humo/resultados/20261209T215022Z/resultado_humo.json) y [captura local](../pruebas/48_humo/resultados/20261209T215022Z/portada.png).

### Cobertura del backend

![Cobertura de líneas por módulo, ejecución del 9 de diciembre de 2026](../pruebas/42_cobertura/resultados/20261209_164541/G13_cobertura_por_modulo.png)

### Vista rápida de humo

*Diagrama del recorrido de humo del 2 de diciembre de 2026 (figura incluida en las evidencias que se entregan aparte).*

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
| [`pruebas/38_ta024_metricas`](../pruebas/38_ta024_metricas/) | Scripts de latencia, carga, voz, Lighthouse y generación de gráficos. |
| [`pruebas/42`–`47`](../pruebas/) | Cobertura, caja negra, agentes, consolidación por tipo y recorridos E2E. |
| [`Entregables/Casos_de_Prueba_Seis_Baterias`](../Entregables/Casos_de_Prueba_Seis_Baterias/) | Informes de entrega y evidencia fechada de ejecución. |

Para el inventario histórico de validaciones del Sprint 1, consulta el [README de pruebas](../pruebas/README.md). La batería E2E tiene su propia carpeta ([09_e2e](09_e2e/README.md)).
