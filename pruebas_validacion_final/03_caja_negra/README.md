# Prueba de caja negra

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

## Escenario

Se prueba la aplicación publicada como lo haría un usuario, sin mirar el código interno: 8 escenarios con 42 condiciones (registro con aviso de privacidad, autorización de sesiones, interrogatorio, pedido de exámenes, diagnóstico final, reporte, Panel Doctor con grupos, y voz y avatares por rol).

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | Caja negra (interfaz y API observables) |
| Herramientas | Playwright 1.63.0 (Chromium) y peticiones HTTP |
| Sitio probado | Despliegue de desarrollo en Vercel |
| Datos | Cuentas y sesiones temporales, borradas al terminar (7 cuentas y 39 sesiones) |
| Fecha de la corrida | 25 al 27/11/2026 |
| Duración | 249,15 s |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
$env:BASE_URL = 'http://localhost:3000'
node pruebas/43_caja_negra/caja_negra.cjs
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Condiciones evaluadas | 42 |
| Aprobadas | 41 (97,6 %) |
| Fallidas | 1 (escenario 5: diagnóstico final y cierre) |
| Bloqueadas por cuota del modelo | 0 |

### Archivos de resultado

| Archivo | Origen en el repositorio |
|:--|:--|
| [`cuadro_resultados.md`](resultados/cuadro_resultados.md) | `pruebas/43_caja_negra/resultados/20261125/cuadro_resultados.md` |
| [`resultados.csv`](resultados/resultados.csv) | `pruebas/43_caja_negra/resultados/20261125/resultados.csv` |
| [`resultados.json`](resultados/resultados.json) | `pruebas/43_caja_negra/resultados/20261125/resultados.json` |
| [`resultados_consola_20261125.txt`](resultados/resultados_consola_20261125.txt) | `pruebas/43_caja_negra/resultados_consola_20261125.txt` |
| [`consola_repeticion_20261127.txt`](resultados/consola_repeticion_20261127.txt) | `pruebas/43_caja_negra/consola_repeticion_20261127.txt` |
| [`caja_negra.csv`](resultados/caja_negra.csv) | `pruebas/46_pruebas_por_tipo/resultados/caja_negra.csv` |
| [`caja_negra.json`](resultados/caja_negra.json) | `pruebas/46_pruebas_por_tipo/resultados/caja_negra.json` |

## Código de prueba

- [`codigo/caja_negra.cjs`](codigo/caja_negra.cjs)
- [`codigo/graficar.py`](codigo/graficar.py)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](03_Prueba_caja_negra_Validacion_final.pdf)
- [Informe editable (Word)](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/03_Prueba_caja_negra_Validacion_final.docx)

## Alcance

Requiere Playwright y una URL de destino; crea cuentas temporales en Supabase. El resultado no es 100 %: hay una condición fallida documentada en `resultados/cuadro_resultados.md`.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
