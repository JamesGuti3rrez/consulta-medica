# Prueba de humo

> **08 · DISPONIBILIDAD BÁSICA** · [← Volver al catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md)

## Propósito

Confirmar que la aplicación inicia y que los recorridos esenciales responden en el entorno probado.

## Qué cubre

- Página principal y endpoints de estado/OpenAPI.
- Catálogo de casos y estado de voz del perfil probado.
- Creación y lectura autorizada de una consulta de invitado, primer turno del paciente y carga de la portada en Chromium.

## Arranque del entorno y ejecución documentada

El comando inicia un backend aislado, valida API y navegador Chromium, guarda resultados y detiene el proceso al terminar. Usa stores locales y no llama a Groq ni a Supabase.

~~~powershell
npm run test:smoke
~~~

Cada corrida crea JSON, resumen de consola, log del servidor y una captura de portada en pruebas/48_humo/resultados.

## Resultado documentado

El 9 dic 2026 se aprobaron 11/11 comprobaciones: estado, OpenAPI, proyección pública del caso, creación y lectura autorizada de sesión, primer turno con el proveedor local, portada en Chromium y cero errores JavaScript. El perfil usó casos locales y sesiones en memoria; no hizo llamadas a servicios externos.

![Captura de la portada en Chromium durante la prueba local](../48_humo/resultados/20261209T215022Z/portada.png)

*Recorrido comprobado por la prueba de humo (figura incluida en las evidencias que se entregan aparte).*

## Informe y evidencia

- [Informe PDF](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/08_Prueba_humo_Validacion_final.pdf)
- Informe editable DOCX (se entrega aparte)
- Resultado estructurado JSON (se entrega aparte)
- Captura del primer turno (se entrega aparte)
- Captura de terminal (se entrega aparte)
- [Código del arnés reproducible](../48_humo/humo.cjs)
- [Resultado JSON de la corrida del 9 dic 2026](../48_humo/resultados/20261209T215022Z/resultado_humo.json)
- [Transcripción breve de consola](../48_humo/resultados/20261209T215022Z/resumen.txt)

## Alcance

El resultado corresponde al perfil local registrado y no confirma por sí solo el estado actual del despliegue remoto.

---

[← Catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md) · [Histórico de pruebas](../README.md)
