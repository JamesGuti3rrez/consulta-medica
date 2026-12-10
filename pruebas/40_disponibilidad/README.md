# Disponibilidad del despliegue

## Escenario

Un monitor consulta el sitio publicado cada minuto (`/api/status`) y cada 15 minutos abre una consulta de invitado y envía un turno al paciente, para medir si la API y el flujo completo con el modelo de lenguaje están disponibles.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramienta | Python con httpx |
| Sitio | Despliegue de desarrollo en Vercel |
| Corrida | Parcial, 25/11/2026 de 16:31 a 17:19 |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend\.venv\Scripts\python.exe pruebas\40_disponibilidad\monitor_disponibilidad.py --horas 8
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Consultas de estado | 49/49 con HTTP 200 |
| Inicios de consulta | 4/4 con HTTP 200 |
| Turnos con el modelo | 3 de 4 con HTTP 200; 1 con HTTP 503 |

## Archivos

- [`monitor_disponibilidad.py`](monitor_disponibilidad.py): código de la prueba
- [`resultados/prueba_parcial_20261125/muestras.csv`](resultados/prueba_parcial_20261125/muestras.csv): muestras de la corrida (una fila por medición)

La corrida guardada es parcial (unos 50 minutos), no la de 8 horas que el arnés permite.
