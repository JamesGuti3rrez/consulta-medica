# Caja negra

## Escenario

Se prueba el sitio publicado como un usuario, en 8 escenarios con 42 condiciones, con Playwright y peticiones HTTP.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramienta | Playwright 1.63.0 (Chromium) |
| Fecha de la corrida | 25 al 27/11/2026 |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
$env:BASE_URL = 'http://localhost:3000'
node pruebas/43_caja_negra/caja_negra.cjs
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Condiciones | 41 de 42 aprobadas (97,6 %); 1 fallida en el escenario 5 |

## Archivos

- [`caja_negra.cjs`](caja_negra.cjs): código de la prueba
- [`graficar.py`](graficar.py): gráficos de resultados
- [`resultados/20261125/`](resultados/20261125/): salida de la corrida
- [`intentos/`](intentos/): primera corrida, conservada
- [`resultados_consola_20261125.txt`](resultados_consola_20261125.txt): consola de la corrida
- [`consola_repeticion_20261127.txt`](consola_repeticion_20261127.txt): consola de la repetición

Ficha completa: [`pruebas_validacion_final/03_caja_negra`](../../pruebas_validacion_final/03_caja_negra/README.md).
