# Prueba de humo

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

## Escenario

Tras arrancar la aplicación se comprueba que lo esencial funciona: la página principal, el estado de la API, el catálogo de casos, crear y leer una consulta de invitado, el primer turno con el paciente y la portada en el navegador sin errores de JavaScript.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | Humo (disponibilidad básica) |
| Herramientas | Node.js y Playwright (Chromium) |
| Entorno | Backend aislado levantado por el propio arnés, con casos locales y sesiones en memoria; sin Groq ni Supabase |
| Fecha de la corrida | 09/12/2026 (21:50 UTC) |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
npm run test:smoke
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Comprobaciones | 11 |
| Aprobadas | 11 (100 %) |
| Errores de JavaScript | 0 |

![Salida de la prueba](resultados/portada.png)

### Archivos de resultado

| Archivo | Origen en el repositorio |
|:--|:--|
| [`portada.png`](resultados/portada.png) | `pruebas/48_humo/resultados/20261209T215022Z/portada.png` |
| [`resultado_humo.json`](resultados/resultado_humo.json) | `pruebas/48_humo/resultados/20261209T215022Z/resultado_humo.json` |
| [`resumen.txt`](resultados/resumen.txt) | `pruebas/48_humo/resultados/20261209T215022Z/resumen.txt` |

## Código de prueba

- [`codigo/humo.cjs`](codigo/humo.cjs)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](08_Prueba_humo_Validacion_final.pdf)

## Alcance

Corresponde al perfil local registrado; no confirma por sí solo el estado del despliegue en Render.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
