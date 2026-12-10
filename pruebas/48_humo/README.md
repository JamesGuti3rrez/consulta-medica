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
- [`resultados/20261209T215022Z/`](resultados/20261209T215022Z/): salida de la corrida (JSON, resumen y captura)

Ficha completa: [`pruebas_validacion_final/08_humo`](../../pruebas_validacion_final/08_humo/README.md).
