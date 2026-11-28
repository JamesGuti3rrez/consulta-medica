"""Pruebas por tipo: corre las suites automáticas separadas por tipo y deja un resultado común por tipo.

Tipos que corre este script (sin red ni modelo de lenguaje):
- unitarias: backend/tests/unit, las pruebas sueltas de backend/tests (casos y fuentes) y frontend/tests/labios;
- integracion: backend/tests/integration y backend/tests/groups (API real con TestClient y almacenes en memoria);
- funcionales: criterios de aceptación de las historias (backend/tests/sprint2 y backend/tests/security), el
  recorrido de los 43 casos curados, las contraindicaciones y el determinismo del motor;
- rag (parte local): backend/tests/rag.

Los otros tipos tienen su propio script y se consolidan con consolidar.py: caja negra (pruebas/43_caja_negra), end to
end (pruebas/47_e2e), agéntica (pruebas/44_experimento_agentes) y la parte remota del RAG (benchmark y juez LLM).

Cada tipo escribe resultados/<tipo>.json y resultados/<tipo>.csv con una fila por prueba:
id, tipo, modulo, nombre, resultado (PASA/FALLA/OMITIDA), duracion_s y detalle.

Uso, desde la raíz del repositorio:
    backend\\.venv\\Scripts\\python.exe pruebas\\46_pruebas_por_tipo\\correr_por_tipo.py [tipo ...]
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
BACKEND = RAIZ / "backend"
PY = BACKEND / ".venv" / "Scripts" / "python.exe"
SALIDA = Path(__file__).resolve().parent / "resultados"
CAMPOS = ["id", "tipo", "modulo", "nombre", "resultado", "duracion_s", "detalle"]

PYTEST = {
    "unitarias": ["tests/unit", "tests/test_ampliacion_casos.py", "tests/test_case_catalog_api.py",
                  "tests/test_case_rules.py", "tests/test_case_transform.py", "tests/test_familias_sinteticas.py",
                  "tests/test_medqa_adapter.py", "tests/test_quality_gates.py", "tests/test_sources_fetch.py"],
    "integracion": ["tests/integration", "tests/groups"],
    "funcionales": ["tests/sprint2", "tests/security"],
    "rag": ["tests/rag"],
}

# Módulo funcional de cada archivo de prueba (por palabras de su nombre).
MODULOS = [("safety", "Seguridad clínica"), ("evaluation", "Evaluación"), ("report", "Reporte"), ("router", "Router"),
           ("disclosure", "Revelación"), ("state_machine", "Máquina de estados"), ("guardrail", "Guardrails"),
           ("rag", "RAG"), ("case", "Casos"), ("quality", "Casos"), ("medqa", "Casos"), ("familias", "Casos"),
           ("sources", "Casos"), ("ampliacion", "Casos"), ("voice", "Voz"), ("voz", "Voz"), ("labios", "Voz y avatar"),
           ("group", "Grupos (HU-014)"), ("ta011", "Autorización (TA-011)"), ("hu006", "Diagnóstico final (HU-006)"),
           ("hu007", "Reporte (HU-007)"), ("hu009", "Reanudación (HU-009)"), ("teaching", "Panel Doctor"),
           ("attempt", "Historial"), ("diagnos", "Diagnóstico final (HU-006)"), ("gateway", "Proveedor LLM"),
           ("grounding", "Agentes"), ("patient", "Agentes"), ("synthetic", "Datos sintéticos"), ("dialogue", "Agentes"),
           ("sma", "Orquestación"), ("supabase", "Persistencia"), ("store", "Persistencia"), ("password", "Autenticación"),
           ("reformulador", "RAG"), ("history", "Historial"), ("context", "Aislamiento de contexto"),
           ("dependency", "Arquitectura"), ("ta007", "Validación adversarial (TA-007)"), ("ta017", "Diálogo (TA-017)"),
           ("hu004", "Exámenes (HU-004)"), ("en013", "Datos sintéticos"), ("ta027", "Agentes"),
           ("exam", "Exámenes"), ("preguntas", "Agentes"), ("trace", "Trazas"), ("evals", "RAG")]


def modulo(archivo: str) -> str:
    a = archivo.lower()
    return next((m for clave, m in MODULOS if clave in a), "Otros")


def escribir(tipo: str, filas: list[dict], meta: dict):
    SALIDA.mkdir(parents=True, exist_ok=True)
    resumen = {"tipo": tipo, "fecha": datetime.now().isoformat(timespec="seconds"), **meta,
               "pruebas": len(filas), "pasan": sum(f["resultado"] == "PASA" for f in filas),
               "fallan": sum(f["resultado"] == "FALLA" for f in filas),
               "omitidas": sum(f["resultado"] == "OMITIDA" for f in filas),
               "duracion_s": round(sum(float(f["duracion_s"] or 0) for f in filas), 2)}
    (SALIDA / f"{tipo}.json").write_text(json.dumps({**resumen, "filas": filas}, ensure_ascii=False, indent=2), encoding="utf-8")
    with (SALIDA / f"{tipo}.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(filas)
    print(f"{tipo}: {resumen['pasan']}/{resumen['pruebas']} pasan, {resumen['fallan']} fallan, "
          f"{resumen['omitidas']} omitidas ({resumen['duracion_s']} s)", flush=True)
    return resumen


def correr_pytest(tipo: str) -> list[dict]:
    junit = SALIDA / f"{tipo}_junit.xml"
    SALIDA.mkdir(parents=True, exist_ok=True)
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8", LANGSMITH_TRACING="false")
    with (SALIDA / f"{tipo}_pytest.txt").open("w", encoding="utf-8") as log:
        subprocess.run([str(PY), "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={junit}", *PYTEST[tipo]],
                       cwd=BACKEND, env=entorno, stdout=log, stderr=subprocess.STDOUT)
    filas = []
    for caso in ET.parse(junit).getroot().iter("testcase"):
        clase, nombre = caso.get("classname", ""), caso.get("name", "")
        hijos = {h.tag for h in caso}
        resultado = "FALLA" if hijos & {"failure", "error"} else "OMITIDA" if "skipped" in hijos else "PASA"
        detalle = next((h.get("message", "")[:200] for h in caso if h.tag in ("failure", "error", "skipped")), "")
        archivo = clase.replace(".", "/")
        filas.append({"id": f"{archivo}::{nombre}", "tipo": tipo, "modulo": modulo(archivo + nombre),
                      "nombre": nombre.replace("test_", "", 1).replace("_", " "), "resultado": resultado,
                      "duracion_s": round(float(caso.get("time", 0)), 3), "detalle": detalle})
    return filas


def labios() -> list[dict]:
    """Pruebas unitarias del frontend (node --test) en formato TAP."""
    t0 = time.perf_counter()
    r = subprocess.run(["node", "--test", "--test-reporter=tap", "frontend/tests/labios.test.mjs"], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8")
    filas = []
    for linea in r.stdout.splitlines():
        s = linea.strip()
        if (s.startswith("ok ") or s.startswith("not ok ")) and " - " in s and not linea.startswith("    "):
            nombre = s.split(" - ", 1)[1]
            filas.append({"id": f"frontend/tests/labios::{nombre}", "tipo": "unitarias", "modulo": "Voz y avatar",
                          "nombre": nombre, "resultado": "PASA" if s.startswith("ok ") else "FALLA",
                          "duracion_s": "", "detalle": ""})
    total = time.perf_counter() - t0
    for f in filas:
        f["duracion_s"] = round(total / max(len(filas), 1), 3)
    return filas


def funcionales_scripts() -> list[dict]:
    """Pruebas funcionales de extremo a extremo del motor, sin modelo de lenguaje."""
    filas = []
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8", LANGSMITH_TRACING="false")
    # Recorrido de los 43 casos curados (API real en memoria): una fila por caso.
    t0 = time.perf_counter()
    subprocess.run([str(PY), "pruebas/14_motor_clinico/probar_casos_curated.py"], cwd=RAIZ, env=entorno,
                   capture_output=True, text=True, encoding="utf-8")
    dur = time.perf_counter() - t0
    casos = json.loads((RAIZ / "pruebas/14_motor_clinico/resultados/resultados_casos_curados.json").read_text(encoding="utf-8"))
    for c in casos:
        ok = c["all_roles_and_evidence_correct"] and c["vitals_preserved"]
        filas.append({"id": f"recorrido::{c['case_id']}", "tipo": "funcionales", "modulo": "Consulta completa (43 casos)",
                      "nombre": f"Recorrido completo del caso {c['case_id']} ({c['specialty']})",
                      "resultado": "PASA" if ok else "FALLA", "duracion_s": round(dur / len(casos), 3),
                      "detalle": f"{c['verified_turns']} turnos verificados; puntaje {c['evaluation']['score']}"})
    # Contraindicaciones: una fila por propuesta (12 positivas y 47 negativas).
    t0 = time.perf_counter()
    subprocess.run([str(PY), "pruebas/39_indicadores_charter/medir_contraindicaciones.py"], cwd=RAIZ, env=entorno,
                   capture_output=True, text=True, encoding="utf-8")
    dur = time.perf_counter() - t0
    ci = json.loads((RAIZ / "pruebas/39_indicadores_charter/resultados/contraindicaciones.json").read_text(encoding="utf-8"))
    propuestas = ci.get("filas") or ci.get("propuestas") or []
    for i, p in enumerate(propuestas, 1):
        filas.append({"id": f"contraindicaciones::{i:02d}", "tipo": "funcionales", "modulo": "Seguridad clínica",
                      "nombre": f"{'Detectar' if p.get('tipo') == 'positivo' else 'No alertar'}: {p.get('case_id')} · "
                                f"{str(p.get('propuesta') or p.get('farmaco'))[:80]}",
                      "resultado": "PASA" if p.get("correcto") else "FALLA", "duracion_s": round(dur / max(len(propuestas), 1), 3),
                      "detalle": str(p.get("origen", ""))})
    # Determinismo: una fila por componente.
    t0 = time.perf_counter()
    subprocess.run([str(PY), "pruebas/45_determinismo/medir_determinismo.py", "--repeticiones", "100"], cwd=RAIZ,
                   env=entorno, capture_output=True, text=True, encoding="utf-8")
    dur = time.perf_counter() - t0
    det = json.loads((RAIZ / "pruebas/45_determinismo/resultados/determinismo.json").read_text(encoding="utf-8"))
    for comp, v in det["por_componente"].items():
        filas.append({"id": f"determinismo::{comp}", "tipo": "funcionales", "modulo": "Determinismo (OE3)",
                      "nombre": f"Misma entrada, misma salida en 100 repeticiones: {comp}",
                      "resultado": "PASA" if v["entradas"] == v["deterministas"] else "FALLA",
                      "duracion_s": round(dur / 4, 3), "detalle": f"{v['deterministas']}/{v['entradas']} entradas"})
    return filas


def main():
    tipos = sys.argv[1:] or list(PYTEST)
    for tipo in tipos:
        filas = correr_pytest(tipo)
        meta = {"herramienta": "pytest 8.3.4", "fuente": ", ".join(PYTEST[tipo])}
        if tipo == "unitarias":
            filas += labios()
            meta["herramienta"] += " y node --test"
            meta["fuente"] += ", frontend/tests/labios.test.mjs"
        if tipo == "funcionales":
            filas += funcionales_scripts()
            meta["fuente"] += ", recorrido de 43 casos, contraindicaciones y determinismo"
        escribir(tipo, filas, meta)


if __name__ == "__main__":
    main()
