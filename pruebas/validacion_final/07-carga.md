# Prueba de carga

> **07 · RENDIMIENTO** · [← Volver al catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md)

## Propósito

Medir cómo varían latencia, caudal y errores del API al aumentar sesiones concurrentes.

## Qué cubre

- Niveles de concurrencia 1, 2, 4 y 8.
- Tres repeticiones y cinco turnos por sesión en la corrida documentada.
- Percentiles de latencia, respuestas exitosas y errores.

## Código y ejecución

Implementación: pruebas/38_ta024_metricas/codigo/02_carga_concurrente.py.

~~~powershell
backend/.venv/Scripts/python.exe pruebas/38_ta024_metricas/codigo/02_carga_concurrente.py --concurrencias 1 2 4 8 --turnos 5
~~~

## Resultado documentado

El 2 dic 2026 se registraron 225/225 turnos exitosos y cero errores observados en los niveles 1–8. Percentiles y detalles están en el JSON y CSV del consolidado.

*Latencia medida por nivel de concurrencia (figura incluida en las evidencias que se entregan aparte).*

## Informe y evidencia

- [Informe PDF](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/07_Prueba_carga_Validacion_final.pdf)
- Informe editable DOCX (se entrega aparte)
- Consolidado JSON (se entrega aparte)
- Captura de terminal (se entrega aparte)
- [Código del arnés](../38_ta024_metricas/codigo/02_carga_concurrente.py)

## Alcance

La medición corresponde al entorno y configuración local registrados. No representa un SLA de producción ni capacidad universal; compara resultados solo con entornos y cargas equivalentes.

---

[← Catálogo de la validación final](../PRUEBAS_VALIDACION_FINAL.md) · [Histórico de pruebas](../README.md)
