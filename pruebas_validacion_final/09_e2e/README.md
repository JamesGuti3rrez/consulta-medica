# Prueba end to end (E2E)

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

> **Corrida con Selenium, video y el modelo real (17/12/2026):** los mismos 28 pasos de los cuatro recorridos contra el backend local, 28/28 aprobados, con un video por recorrido. Detalle en [`selenium_20261217/`](selenium_20261217/README.md).

## Escenario

Cuatro recorridos completos de un usuario por la interfaz del sitio publicado, de la portada al cierre: invitado en escritorio, invitado en celular (390 × 844), alumno con cuenta, y doctor y alumno con grupo, actividad asignada y entrega. Las cuentas son temporales y se borran al terminar.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | End to end (E2E) |
| Herramientas | Node.js 22.19.0 y Playwright 1.63.0 (Chromium) |
| Entorno | Despliegue de desarrollo en Vercel (`https://consulta-medica-three.vercel.app`), con Groq y Supabase |
| Fecha de la corrida | 27/11/2026 (09:13 a 09:22, hora de Lima) |

**Cómo ejecutarla** (desde la raíz del repositorio; necesita el `.env` con el acceso de administración de Supabase):

~~~powershell
node pruebas/47_e2e/e2e.cjs
# contra Render:
$env:BASE_URL = "https://consulta-medica-c51w.onrender.com"; node pruebas/47_e2e/e2e.cjs
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Pasos | 28/28 aprobados |
| Recorridos | 4/4 completos |
| Cuentas y sesiones temporales borradas | 7 cuentas y 5 sesiones, 0 errores |

![Hoja de evaluación al final del recorrido 1](resultados/R1_paso06.png)

### Archivos de resultado

| Archivo | Origen en el repositorio |
|:--|:--|
| [`resultados.json`](resultados/resultados.json) | `pruebas/47_e2e/resultados/20261127/resultados.json` |
| [`consola_intento_20261127.txt`](resultados/consola_intento_20261127.txt) | `pruebas/47_e2e/consola_20261127.txt` (ejecución anterior cortada en R4.6; no se cuenta) |
| [`R1_paso06.png`](resultados/R1_paso06.png), [`R4_panel_doctor_final.png`](resultados/R4_panel_doctor_final.png) | `pruebas/47_e2e/resultados/20261127/` (ahí están las 29 capturas) |

## Código de prueba

- [`codigo/e2e.cjs`](codigo/e2e.cjs)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba.

## Informe

- [Informe PDF](09_Prueba_e2e_Validacion_final.pdf)

## Alcance

La corrida se hizo contra Vercel, hoy despliegue alterno. Render sirve la misma aplicación; para confirmarlo allí, repetir con `BASE_URL`.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
