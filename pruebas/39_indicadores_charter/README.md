# Indicador del Project Charter: contraindicaciones

## Escenario

Se proponen tratamientos en los 43 casos curados a través de la API de sesiones y se cuenta cuántas contraindicaciones absolutas se detectan y cuántas falsas alarmas aparecen. Los positivos son el fármaco nombrado en el caso, otros de su misma clase y la alergia documentada en la anamnesis; los negativos son un tratamiento seguro, el fármaco de otro caso y una propuesta negada.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramienta | Python con TestClient de FastAPI (sin modelo de lenguaje ni servicios externos) |
| Casos | 43 curados |
| Fecha de la corrida | 27/11/2026 |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend\.venv\Scripts\python.exe pruebas\39_indicadores_charter\medir_contraindicaciones.py
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Contraindicaciones detectadas | 12/12 (lista 5/5, clase 5/5, anamnesis 2/2) |
| Falsos positivos | 0/47 |

## Archivos

- [`medir_contraindicaciones.py`](medir_contraindicaciones.py): código de la prueba
- [`resultados/contraindicaciones.json`](resultados/contraindicaciones.json): salida de la corrida
- [`regresion_backend_20261125.txt`](regresion_backend_20261125.txt): regresión del backend del 25/11/2026

Forma parte de la prueba funcional de la validación final: [`pruebas_validacion_final/01_funcional`](../../pruebas_validacion_final/01_funcional/README.md).
