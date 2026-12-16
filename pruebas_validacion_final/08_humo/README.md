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

## Corrida del 16/12/2026

Se repitió la prueba en un clon limpio (commit `793223133c13d699e70ff3a3a6359643c47b5c53`, rama `main`) y se agregó el recorrido en Chromium que cita el informe PDF (iniciar la consulta y enviar el primer turno). Evidencia completa en [`resultados/20261216/`](resultados/20261216/).

| Medida | Resultado |
|:--|:--|
| `npm run test:smoke` (API y portada, HM-00…HM-10) | 11/11 aprobadas |
| Recorrido en Chromium (NV-01…NV-04): portada, consulta CIR-005 iniciada en «Tu turno», primer turno con respuesta del paciente | 4/4 aprobados |
| Errores de JavaScript | 0 |
| Equipo | Windows 10 Pro 10.0.19045, Intel Core i5-10400 (12 hilos), 23,8 GiB de RAM; Node.js 22.19.0, Playwright 1.63.0 (Chromium 153), Python 3.13.7 |
| Ejecutor | Rodrigo Nicolás Flores Álvarez |

**Cómo ejecutarla** (desde la raíz de un clon limpio):

~~~powershell
npm install
npm run setup -- --extras dev
npm run build
npm run test:smoke
node pruebas/48_humo/navegador_humo.cjs pruebas_validacion_final/08_humo/resultados/AAAAMMDD
backend/.venv/Scripts/python.exe pruebas/48_humo/evidencia_humo.py pruebas_validacion_final/08_humo/resultados/AAAAMMDD
~~~

`npm run build` genera los estilos de Tailwind y las imágenes de la portada, que no están en el repositorio. Sin ese paso la prueba igual pasa, pero la portada se ve sin estilos (el servidor responde 404 a `tailwind-portada.css` y `consulta-1600.webp`); la primera corrida del 16/12 se descartó por eso y se repitió después del build.

![Primer turno visible en Chromium](resultados/20261216/primer_turno_visible.png)

| Archivo | Contenido |
|:--|:--|
| [`resultado_humo.json`](resultados/20261216/resultado_humo.json), [`resumen.txt`](resultados/20261216/resumen.txt), [`portada.png`](resultados/20261216/portada.png) | Salida de `npm run test:smoke` |
| [`servidor_uvicorn.txt`](resultados/20261216/servidor_uvicorn.txt) | Registro del servidor (el arnés lo llama `server.log`; se renombró porque `*.log` está en `.gitignore`) |
| [`consola_humo.txt`](resultados/20261216/consola_humo.txt), [`consola_navegador.txt`](resultados/20261216/consola_navegador.txt) | Consola de las dos ejecuciones |
| [`navegador.json`](resultados/20261216/navegador.json), [`navegador.log`](resultados/20261216/navegador.log) | Pasos del recorrido en Chromium; consola del navegador, peticiones a la API y registro del servidor |
| [`portada_en_chromium.png`](resultados/20261216/portada_en_chromium.png), [`consulta_iniciada.png`](resultados/20261216/consulta_iniciada.png), [`primer_turno_visible.png`](resultados/20261216/primer_turno_visible.png) | Capturas de Chromium |
| [`terminal_humo.png`](resultados/20261216/terminal_humo.png) | Consola de las dos ejecuciones renderizada como imagen (no es una captura de pantalla) |
| [`entorno.json`](resultados/20261216/entorno.json), [`ejecucion.json`](resultados/20261216/ejecucion.json) | Perfil del servidor; fecha, ejecutor, equipo, versiones, commit y comandos |
| [`graficos/duracion_http.png`](resultados/20261216/graficos/duracion_http.png), [`graficos/comprobaciones.png`](resultados/20261216/graficos/comprobaciones.png) | Duración de las comprobaciones HTTP y comprobaciones aprobadas por bloque |

### Archivos citados por el informe PDF

El informe PDF describe la corrida del 02/12/2026 (9 comprobaciones PH-01…PH-08) y cita sus archivos en `Entregables/Casos_de_Prueba_Seis_Baterias/Evidencias/Carga_y_Humo_20261202/`. Esa carpeta **nunca se subió al repositorio** (no aparece en ningún commit) ni se conserva en el equipo, así que los originales no se pueden recuperar. Cada archivo citado tiene ahora su equivalente regenerado en la corrida del 16/12:

| Archivo citado en el PDF | Equivalente regenerado (16/12/2026) |
|:--|:--|
| `entorno.json` | [`resultados/20261216/entorno.json`](resultados/20261216/entorno.json) |
| `ejecucion.json` | [`resultados/20261216/ejecucion.json`](resultados/20261216/ejecucion.json) |
| `Humo/resultado_humo.json` | [`resultados/20261216/resultado_humo.json`](resultados/20261216/resultado_humo.json) |
| `Humo/navegador.json` y `navegador.log` | [`navegador.json`](resultados/20261216/navegador.json) y [`navegador.log`](resultados/20261216/navegador.log) |
| `Humo/terminal_humo.png` | [`terminal_humo.png`](resultados/20261216/terminal_humo.png) (consola renderizada, no captura de pantalla) |
| `Humo/portada_en_chromium.png`, `consulta_iniciada.png`, `primer_turno_visible.png` | Las tres capturas en [`resultados/20261216/`](resultados/20261216/) |
| `Graficos/` | [`resultados/20261216/graficos/`](resultados/20261216/graficos/) |

Los identificadores cambian (el PDF usa PH-01…PH-08; el arnés actual usa HM-00…HM-10 para la API y NV-01…NV-04 para Chromium), pero cubren las mismas rutas y el mismo recorrido de invitado.

## Código de prueba

- [`codigo/humo.cjs`](codigo/humo.cjs)
- [`codigo/navegador_humo.cjs`](codigo/navegador_humo.cjs) (recorrido en Chromium)
- [`codigo/evidencia_humo.py`](codigo/evidencia_humo.py) (entorno, ejecución, consola en imagen y gráficos)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](08_Prueba_humo_Validacion_final.pdf)

## Alcance

Corresponde al perfil local registrado; no confirma por sí solo el estado del despliegue en Render.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
