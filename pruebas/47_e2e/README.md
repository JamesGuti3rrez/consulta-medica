# Pruebas end to end (E2E)

## Escenario

Cuatro recorridos completos de un usuario por la interfaz del sitio, de la portada al cierre: invitado en escritorio, invitado en celular (390 × 844), alumno con cuenta, y doctor y alumno con grupo, actividad asignada y entrega. Las cuentas son temporales y se borran al terminar.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramienta | Playwright 1.63.0 (Chromium) |
| Sitio | Despliegue de desarrollo en Vercel |
| Fecha de la corrida | 27/11/2026 |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
node pruebas/47_e2e/e2e.cjs
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Pasos | 28/28 aprobados |
| Cuentas y sesiones temporales borradas | 7 cuentas y 5 sesiones |

## Archivos

- [`e2e.cjs`](e2e.cjs): código de la prueba
- [`resultados/20261127/resultados.json`](resultados/20261127/resultados.json): salida de la corrida con los 28 pasos
- [`consola_20261127.txt`](consola_20261127.txt): consola de otra ejecución, que se cortó en el recorrido 4; se conserva como intento
