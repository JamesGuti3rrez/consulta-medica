"""Sondeo del detector de alergias de la anamnesis (backend/server/engine/safety/service.py) tras el commit 5b1dc7b.

Ejecutar desde la carpeta backend:
    .venv\\Scripts\\python.exe ..\\pruebas_validacion_final\\registro_defectos\\evidencias\\sondeo_alergias.py

Parte 1: frases redactadas para probar los límites de la heurística (no salen de los casos).
Parte 2: el dato «.alergias» de cada caso curado de data/cases/curated, para ver si algún caso real cae en esos límites.
Parte 3: las mismas frases con la versión anterior al parche (service.py de cfed988, leída con git show), para ver
qué cambió el commit 5b1dc7b.
"""
import glob
import importlib.util
import subprocess
import tempfile
import json
import os
import sys

sys.path.insert(0, os.getcwd())
from server.engine.safety.service import _anamnesis_allergy_terms  # noqa: E402

FRASES = [
    ("Niega alergia a la penicilina.", "no debe alertar"),
    ("Alérgico a penicilina.", "debe alertar"),
    ("Alergias: penicilina.", "debe alertar"),
    ("Presentó edema de glotis tras recibir ibuprofeno.", "debe alertar"),
    ("La aspirina le provoca broncoespasmo.", "debe alertar"),
    ("Alergia a la penicilina negada por la madre.", "no debe alertar"),
    ("No sabe si es alérgico a la penicilina.", "dudoso (conservador: alertar)"),
    ("Refiere alergia a sulfas; niega alergia a penicilina.", "no debe alertar por penicilina"),
    ("Niega otras alergias. Alergia a penicilina.", "debe alertar"),
    ("Niega alergias excepto penicilina", "debe alertar"),
]


def terminos(texto):
    return sorted(_anamnesis_allergy_terms([{"evidence_id": "X.antecedente.alergias", "text": texto}]))


def recorrer(obj):
    if isinstance(obj, dict):
        if str(obj.get("evidence_id", "")).endswith(".alergias") and (obj.get("text") or obj.get("value")):
            yield obj
        for v in obj.values():
            yield from recorrer(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from recorrer(v)


print("== Parte 1: frases de prueba")
for frase, esperado in FRASES:
    t = terminos(frase)
    print(f"{'ALERTA' if t else 'sin alerta':10} | esperado: {esperado:32} | {frase} | {len(t)} términos {t[:3]}")

print("\n== Parte 2: casos curados")
for ruta in sorted(glob.glob(os.path.join("..", "data", "cases", "curated", "*.json"))):
    with open(ruta, encoding="utf-8") as f:
        caso = json.load(f)
    for item in recorrer(caso):
        t = sorted(_anamnesis_allergy_terms([item]))
        print(f"{os.path.basename(ruta):14} | {str(item.get('text') or item.get('value'))[:90]} | {len(t)} términos")
        break

print("\n== Parte 3: versión anterior al parche (cfed988) frente a la actual (5b1dc7b en adelante)")
fuente = subprocess.run(["git", "show", "cfed988:backend/server/engine/safety/service.py"], capture_output=True,
                        check=True).stdout
with tempfile.NamedTemporaryFile("wb", suffix=".py", delete=False) as tmp:
    tmp.write(fuente)
spec = importlib.util.spec_from_file_location("service_cfed988", tmp.name)
antes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(antes)
os.unlink(tmp.name)
for frase, esperado in FRASES:
    a = bool(antes._anamnesis_allergy_terms([{"evidence_id": "X.antecedente.alergias", "text": frase}]))
    d = bool(terminos(frase))
    marca = "" if a == d else "  <-- cambió"
    print(f"antes: {'ALERTA' if a else 'sin alerta':10} | ahora: {'ALERTA' if d else 'sin alerta':10} | esperado: {esperado:32} | {frase}{marca}")
