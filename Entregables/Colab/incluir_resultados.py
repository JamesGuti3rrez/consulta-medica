"""Guarda en el notebook de Colab las salidas de las celdas de resultados, para verlas sin ejecutar nada.

Ejecuta localmente, desde la raíz del repositorio, solo las celdas que muestran resultados: las líneas de shell
(«!…»), el clonado, la instalación y la carga de credenciales se saltan. Las salidas se copian al notebook original,
que en Colab sigue pudiendo ejecutarse completo.

Uso, desde la raíz del repositorio (Python con nbclient, ipykernel, pandas y matplotlib):
    python Entregables\\Colab\\incluir_resultados.py
"""
import copy
import json
from pathlib import Path

import nbformat
from nbclient import NotebookClient

RAIZ = Path(__file__).resolve().parents[2]
NB = Path(__file__).resolve().parent / "Paciente_Virtual_Pruebas_y_Metricas.ipynb"

original = nbformat.read(NB, as_version=4)
temporal = copy.deepcopy(original)
ejecutar = []
for i, celda in enumerate(temporal.cells):
    if celda.cell_type != "code":
        continue
    src = celda.source
    if "git clone" in src or "userdata" in src or "pip -q install" in src:
        celda.source = "pass"
        continue
    lineas = [l for l in src.splitlines() if not l.lstrip().startswith(("!", "%"))]
    celda.source = "\n".join(lineas) or "pass"
    ejecutar.append(i)

NotebookClient(temporal, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(RAIZ)}}).execute()
for i in ejecutar:
    original.cells[i].outputs = temporal.cells[i].outputs
    original.cells[i].execution_count = temporal.cells[i].execution_count
nbformat.write(original, NB)
errores = [i for i in ejecutar if any(o.get("output_type") == "error" for o in original.cells[i].outputs)]
print(f"{len(ejecutar)} celdas con resultados guardados; celdas con error: {errores}")
