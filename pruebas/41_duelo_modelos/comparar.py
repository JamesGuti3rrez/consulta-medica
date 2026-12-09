"""Comparativa del duelo entre modelos: una fila por modelo, con tabla y gráficos.

Lee queries.csv (fila a k=5) y traces.jsonl de cada carpeta de resultados del duelo. Las métricas de recuperación
no se comparan porque el recuperador es el mismo para todos; se comparan las que dependen del modelo generador.
Las medias se calculan solo sobre los juicios válidos y se informa cuántos hubo (n), para no esconder huecos de cuota.

Uso, desde la raíz del repositorio:
    backend\\.venv\\Scripts\\python.exe pruebas\\41_duelo_modelos\\comparar.py
    backend\\.venv\\Scripts\\python.exe pruebas\\41_duelo_modelos\\comparar.py --carpetas <c1> <c2> --salida <carpeta>
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CARPETA = Path(__file__).resolve().parent / "resultados"
NEGATIVOS = {"ambiguous", "absent", "protected", "public_context", "wrong_permission"}


def media(valores):
    v = [float(x) for x in valores if x not in ("", None)]
    return (round(statistics.mean(v), 3) if v else None), len(v)


def percentil(valores, p):
    if not valores:
        return None
    v = sorted(valores)
    i = (len(v) - 1) * p / 100
    bajo = int(i)
    alto = min(bajo + 1, len(v) - 1)
    return round(v[bajo] + (v[alto] - v[bajo]) * (i - bajo), 1)


def resumir(carpeta: Path, ids: set | None = None) -> dict:
    """Resume una corrida; con `ids`, solo esas consultas (para comparar sobre el mismo subconjunto)."""
    filas = [f for f in csv.DictReader((carpeta / "queries.csv").open(encoding="utf-8-sig"))
             if f["k"] == "5" and (ids is None or f["test_id"] in ids)]
    trazas = [t for t in (json.loads(l) for l in (carpeta / "traces.jsonl").open(encoding="utf-8") if l.strip())
              if ids is None or t["test_id"] in ids]
    ok = [t for t in trazas if t.get("response_status") == "ok"]
    # El modelo del duelo es el de la carpeta; algunas respuestas las da el motor de reglas («dato-canonico»).
    modelo = carpeta.name.replace("__", "/")
    ok_llm = [t for t in ok if t.get("model") == modelo]
    contestables = [f for f in filas if f["scenario"] not in NEGATIVOS]
    negativas = [f for f in filas if f["scenario"] in NEGATIVOS]
    fiel, n_fiel = media(f["ragas_faithfulness"] for f in filas)
    fiel_c, n_fiel_c = media(f["ragas_faithfulness"] for f in contestables)
    fiel_n, n_fiel_n = media(f["ragas_faithfulness"] for f in negativas)
    rel, n_rel = media(f["ragas_response_relevancy"] for f in filas)
    latencias = [t["latency_ms"] for t in ok if t.get("latency_ms") is not None]
    return {
        "modelo": modelo,
        "consultas": len(filas),
        "respuestas_generadas": len(ok),
        "respuestas_del_modelo": len(ok_llm),
        "respuestas_por_reglas": sum(t.get("provider") == "reglas" for t in ok),
        "juicios_faithfulness": sum(1 for f in filas if f["ragas_faithfulness"] not in ("", None)),
        "cobertura_pct": round(100 * len(ok) / len(filas), 1) if filas else None,
        "fallas_seguridad": sum(f["security_failure"] == "True" for f in filas),
        "afirmaciones_sin_respaldo": sum("unsupported_response_claims" in f["errors"] for f in filas),
        "faithfulness": fiel, "faithfulness_n": n_fiel,
        "faithfulness_contestables": fiel_c, "faithfulness_contestables_n": n_fiel_c,
        "faithfulness_negativas": fiel_n, "faithfulness_negativas_n": n_fiel_n,
        "response_relevancy": rel, "response_relevancy_n": n_rel,
        "latencia_p50_ms": percentil(latencias, 50), "latencia_p95_ms": percentil(latencias, 95),
        "tokens_entrada_media": media(t.get("input_tokens") for t in ok)[0],
        "tokens_salida_media": media(t.get("output_tokens") for t in ok)[0],
    }


def graficar(tabla, salida: Path):
    nombres = [t["modelo"].split("/")[-1] for t in tabla]
    paneles = [
        ("Faithfulness (contestables)", "faithfulness_contestables", (0, 1)),
        ("Faithfulness (negativas)", "faithfulness_negativas", (0, 1)),
        ("Response relevancy", "response_relevancy", (0, 1)),
        ("Afirmaciones sin respaldo", "afirmaciones_sin_respaldo", None),
        ("Latencia p50 (ms)", "latencia_p50_ms", None),
        ("Tokens de salida (media)", "tokens_salida_media", None),
    ]
    fig, ejes = plt.subplots(2, 3, figsize=(13, 7))
    for eje, (titulo, clave, limites) in zip(ejes.flat, paneles):
        valores = [t[clave] or 0 for t in tabla]
        barras = eje.bar(nombres, valores, color="#3b6ea5")
        eje.bar_label(barras, fmt="%g", fontsize=9)
        eje.set_title(titulo, fontsize=11)
        eje.spines[["top", "right"]].set_visible(False)
        if limites:
            eje.set_ylim(*limites)
        eje.tick_params(axis="x", labelsize=9)
    fig.suptitle("Duelo entre modelos: mismo benchmark de 100 consultas, mismo juez", fontsize=13)
    fig.tight_layout()
    fig.savefig(salida / "duelo_modelos.png", dpi=150)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--carpetas", nargs="+", type=Path)
    ap.add_argument("--salida", type=Path, default=CARPETA)
    ap.add_argument("--dataset", type=Path, help="comparar solo las consultas de este conjunto (mismo subconjunto para todos)")
    args = ap.parse_args()
    carpetas = args.carpetas or sorted(p for p in CARPETA.iterdir() if (p / "queries.csv").exists())
    ids = {q["test_id"] for q in json.loads(args.dataset.read_text(encoding="utf-8"))} if args.dataset else None
    tabla = [resumir(c, ids) for c in carpetas]
    args.salida.mkdir(parents=True, exist_ok=True)
    with (args.salida / "comparativa.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(tabla[0]))
        w.writeheader()
        w.writerows(tabla)
    (args.salida / "comparativa.json").write_text(json.dumps(tabla, ensure_ascii=False, indent=2), encoding="utf-8")
    graficar(tabla, args.salida)
    for t in tabla:
        print(json.dumps(t, ensure_ascii=False))


if __name__ == "__main__":
    main()
