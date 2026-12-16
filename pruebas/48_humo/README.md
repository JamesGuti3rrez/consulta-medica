# Prueba de humo

## Escenario

Tras arrancar la aplicación se comprueba que lo esencial funciona: API, catálogo, consulta de invitado, primer turno y portada en el navegador.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramientas | Node.js y Playwright (Chromium) |
| Entorno | Backend aislado con casos locales y sesiones en memoria |
| Fecha de la corrida | 09/12/2026 |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
npm run test:smoke
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Comprobaciones | 11/11 aprobadas |

## Archivos

- [`humo.cjs`](humo.cjs): código de la prueba
- [`navegador_humo.cjs`](navegador_humo.cjs): recorrido en Chromium (consulta iniciada y primer turno)
- [`evidencia_humo.py`](evidencia_humo.py): entorno, ejecución, consola en imagen y gráficos
- [`resultados/20261209T215022Z/`](resultados/20261209T215022Z/): salida de la corrida (JSON, resumen y captura)
- [`resultados/20261216T193246Z/`](resultados/20261216T193246Z/): corrida del 16/12/2026 (11/11); evidencia completa en [`pruebas_validacion_final/08_humo/resultados/20261216/`](../../pruebas_validacion_final/08_humo/resultados/20261216/)

Ficha completa: [`pruebas_validacion_final/08_humo`](../../pruebas_validacion_final/08_humo/README.md).
