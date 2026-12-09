"""Matriz de pruebas por módulo: pruebas, aprobadas y cobertura de líneas (pytest-cov).

Lee cobertura.json y junit.xml de la última ejecución de la suite del backend y agrupa por módulo funcional.

Uso, desde la raíz del repositorio:
    npm run test:coverage
"""
from __future__ import annotations

import csv
import argparse
import json
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CARPETA = Path(__file__).resolve().parent

# Módulo funcional → prefijos de código (ruta relativa a backend/, con «/»). El primero que coincide gana.
MODULOS = [
    ("Orquestación multiagente (LangGraph)", ["server/orchestration/", "server/ai/"]),
    ("Revelación de evidencia (DisclosurePolicy)", ["server/engine/disclosure/"]),
    ("Evaluación y puntaje del caso", ["server/engine/evaluation/"]),
    ("Seguridad clínica (contraindicaciones)", ["server/engine/safety/"]),
    ("Máquina de estados de la consulta", ["server/engine/state_machine/"]),
    ("Validación de diagnóstico", ["server/engine/validation/"]),
    ("Guardrails (fugas e inyección)", ["server/guardrails/"]),
    ("Recuperación de evidencia (RAG)", ["server/rag/"]),
    ("Casos clínicos (catálogo y reglas)", ["server/cases/", "server/domain/"]),
    ("API, autenticación y grupos", ["server/api/", "server/auth.py", "server/groups.py", "server/main.py",
                                     "server/config.py"]),
    ("Persistencia (Supabase)", ["server/persistence/"]),
    ("Voz (edge-tts)", ["server/voice/"]),
    ("Trazas (LangSmith)", ["server/tracing/"]),
    ("Preparación de casos (Quality Gates)", ["case_preparation/"]),
    ("Evaluación del RAG (TA-023, RAGAS)", ["evals/"]),
]

# Carpeta o archivo de pruebas → nivel de prueba.
NIVEL = {"unit": "Unitaria", "integration": "Integración", "security": "Seguridad", "rag": "RAG",
         "groups": "Integración", "sprint2": "Regresión de Sprint 2"}


def modulo_de(ruta: str) -> str:
    for nombre, prefijos in MODULOS:
        if any(ruta.startswith(p) for p in prefijos):
            return nombre
    return "Otros"


def main():
    parser = argparse.ArgumentParser(description="Genera matriz y gráfico desde artefactos de pytest-cov.")
    parser.add_argument("--input-dir", type=Path, default=CARPETA,
                        help="Directorio que contiene cobertura.json y junit.xml")
    parser.add_argument("--output-dir", type=Path, default=CARPETA,
                        help="Directorio de salida para CSV, JSON y PNG")
    args = parser.parse_args()
    source, output = args.input_dir.resolve(), args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    cobertura = json.loads((source / "cobertura.json").read_text(encoding="utf-8"))
    lineas = defaultdict(lambda: [0, 0, 0])   # sentencias, cubiertas, archivos
    for ruta, datos in cobertura["files"].items():
        m = modulo_de(ruta.replace("\\", "/"))
        s = datos["summary"]
        lineas[m][0] += s["num_statements"]
        lineas[m][1] += s["covered_lines"]
        lineas[m][2] += 1

    raiz = ET.parse(source / "junit.xml").getroot()
    por_nivel, fallidas, omitidas, total = Counter(), 0, 0, 0
    for caso in raiz.iter("testcase"):
        partes = caso.get("classname", "").split(".")
        carpeta = partes[1] if len(partes) > 2 else "raiz"
        por_nivel[NIVEL.get(carpeta, "Unitaria (casos y fuentes)")] += 1
        total += 1
        fallidas += any(h.tag in ("failure", "error") for h in caso)
        omitidas += any(h.tag == "skipped" for h in caso)

    filas = []
    for nombre, _ in MODULOS + [("Otros", [])]:
        if nombre not in lineas:
            continue
        n, c, archivos = lineas[nombre]
        if n == 0:
            continue
        filas.append({"modulo": nombre, "archivos": archivos, "sentencias": n, "cubiertas": c,
                      "cobertura_pct": round(100 * c / n, 1)})
    totales = cobertura["totals"]
    resumen = {"pruebas": total, "aprobadas": total - fallidas - omitidas, "fallidas": fallidas,
               "omitidas": omitidas,
               "pruebas_por_nivel": dict(por_nivel), "sentencias": totales["num_statements"],
               "cubiertas": totales["covered_lines"], "cobertura_total_pct": round(totales["percent_covered"], 1),
               "modulos": filas}
    with (output / "matriz_modulos.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    (output / "matriz_modulos.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")

    orden = sorted(filas, key=lambda f: f["cobertura_pct"])
    fig, ax = plt.subplots(figsize=(10, 0.42 * len(orden) + 1.2))
    colores = ["#2a78d6" if f["cobertura_pct"] >= 80 else "#eda100" if f["cobertura_pct"] >= 60 else "#eb6834"
               for f in orden]
    barras = ax.barh([f["modulo"] for f in orden], [f["cobertura_pct"] for f in orden], color=colores)
    ax.bar_label(barras, fmt="%.1f %%", padding=3, fontsize=9)
    ax.axvline(80, color="#52514e", linestyle="--", linewidth=1)
    ax.text(80.5, -0.9, "meta 80 %", fontsize=8, color="#52514e")
    ax.set_xlim(0, 105)
    ax.set_xlabel("Cobertura de líneas (%)")
    ax.set_title(f"Cobertura por módulo · {total} pruebas, {total - fallidas - omitidas} aprobadas, "
                 f"{omitidas} omitidas · "
                 f"total {resumen['cobertura_total_pct']} %", loc="left", fontsize=11, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(output / "G13_cobertura_por_modulo.png", dpi=160)
    plt.close(fig)
    print(json.dumps({k: v for k, v in resumen.items() if k != "modulos"}, ensure_ascii=False))
    for f in filas:
        print(f"{f['modulo']:45s} {f['archivos']:3d} {f['sentencias']:5d} {f['cobertura_pct']:6.1f}")


if __name__ == "__main__":
    main()
