# Determinismo del motor clínico

## Escenario

Para cada uno de los 43 casos se repiten 100 veces las mismas entradas al router, a la política de revelación, al motor de evaluación y al motor de seguridad, y se comprueba que la salida es siempre idéntica. No usa el modelo de lenguaje ni la red.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramienta | Python (motor clínico importado directamente) |
| Repeticiones | 100 por entrada |
| Fecha de la corrida | 27/11/2026 |
| Duración | 276,2 s |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
backend\.venv\Scripts\python.exe pruebas\45_determinismo\medir_determinismo.py --repeticiones 100
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Entradas deterministas | 3 182 de 3 182 (100 %) |
| Router | 430/430 |
| Revelación de evidencia | 2 580/2 580 |
| Evaluación | 129/129 |
| Seguridad | 43/43 |

## Archivos

- [`medir_determinismo.py`](medir_determinismo.py): código de la prueba
- [`resultados/determinismo.json`](resultados/determinismo.json): salida de la corrida

Forma parte de la prueba funcional de la validación final: [`pruebas_validacion_final/01_funcional`](../../pruebas_validacion_final/01_funcional/README.md).
