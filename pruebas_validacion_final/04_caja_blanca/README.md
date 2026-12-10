# Prueba de caja blanca

> Validación final · [← Volver al índice de pruebas](../README.md)

Esta carpeta contiene todo lo de la prueba: este README (escenario, datos técnicos y salidas), el **código** en [`codigo/`](codigo/), los **resultados** en [`resultados/`](resultados/) y el **informe** en PDF.

## Escenario

Se ejecutan todas las suites del backend midiendo qué líneas del código se recorren, para saber qué módulos están bien probados y cuáles quedan poco ejercitados.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Tipo | Caja blanca (cobertura de código) |
| Herramientas | pytest 8.3.4 con pytest-cov |
| Alcance | Todo `backend/server` (6 007 sentencias) |
| Entorno | Local |
| Fecha de la corrida | 09/12/2026 |
| Duración | 143 s |

**Cómo ejecutarla** (desde la raíz del repositorio):

~~~powershell
npm run test:coverage
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Pruebas ejecutadas | 907 (901 aprobadas, 6 omitidas; 3 deseleccionadas) |
| Fallidas | 0 |
| Cobertura de líneas | 82,4 % (4 951 de 6 007 sentencias) |

![Salida de la prueba](resultados/G13_cobertura_por_modulo.png)

### Archivos de resultado

| Archivo | Origen en el repositorio |
|:--|:--|
| [`G13_cobertura_por_modulo.png`](resultados/G13_cobertura_por_modulo.png) | `pruebas/42_cobertura/resultados/20261209_164541/G13_cobertura_por_modulo.png` |
| [`cobertura.json`](resultados/cobertura.json) | `pruebas/42_cobertura/resultados/20261209_164541/cobertura.json` |
| [`junit.xml`](resultados/junit.xml) | `pruebas/42_cobertura/resultados/20261209_164541/junit.xml` |
| [`matriz_modulos.csv`](resultados/matriz_modulos.csv) | `pruebas/42_cobertura/resultados/20261209_164541/matriz_modulos.csv` |
| [`matriz_modulos.json`](resultados/matriz_modulos.json) | `pruebas/42_cobertura/resultados/20261209_164541/matriz_modulos.json` |
| [`pytest.txt`](resultados/pytest.txt) | `pruebas/42_cobertura/resultados/20261209_164541/pytest.txt` |

## Código de prueba

- [`codigo/correr_cobertura.py`](codigo/correr_cobertura.py)
- [`codigo/matriz_modulos.py`](codigo/matriz_modulos.py)

El código de `codigo/` es una copia para consulta. Se ejecuta desde su ubicación original con el comando de arriba, porque sus rutas son relativas a esa carpeta.

## Informe

- [Informe PDF](04_Prueba_caja_blanca_Validacion_final.pdf)
- [Informe editable (Word)](../../Entregables/Casos_de_Prueba_Seis_Baterias/Documentos_Individuales/04_Prueba_caja_blanca_Validacion_final.docx)

## Alcance

La cobertura indica qué código se ejecutó, no que sea correcto; se lee junto con las pruebas funcionales.

---

[← Índice de la validación final](../README.md) · [Histórico de pruebas](../../pruebas/README.md)
