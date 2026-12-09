# Prueba de carga

> **07 · RENDIMIENTO** · [← Volver al catálogo Sprint 3](../PRUEBAS_SPRINT3.md)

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

![Latencia medida por nivel de concurrencia](../../Entregables/Casos_de_Prueba_Seis_Baterias/Evidencias/Carga_y_Humo_20261202/Graficos/G01_latencia_por_concurrencia.png)

## Informe y evidencia

- [Informe PDF](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/07_Prueba_carga_Sprint3.pdf)
- [Informe editable DOCX](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/07_Prueba_carga_Sprint3.docx)
- [Consolidado JSON](../../Entregables/Casos_de_Prueba_Seis_Baterias/Evidencias/Carga_y_Humo_20261202/Carga/consolidado.json)
- [Captura de terminal](../../Entregables/Casos_de_Prueba_Seis_Baterias/Evidencias/Carga_y_Humo_20261202/Carga/terminal_carga.png)
- [Código del arnés](../38_ta024_metricas/codigo/02_carga_concurrente.py)

## Alcance

La medición corresponde al entorno y configuración local registrados. No representa un SLA de producción ni capacidad universal; compara resultados solo con entornos y cargas equivalentes.

---

[← Catálogo Sprint 3](../PRUEBAS_SPRINT3.md) · [Histórico de pruebas](../README.md)
