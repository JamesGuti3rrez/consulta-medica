"""Resume los CSV de Locust por nivel de usuarios y dibuja los dos gráficos de la prueba de carga.

Entrada: carpeta de resultados con nivel_XXu_stats.csv y nivel_XXu_failures.csv (los deja ejecutar_locust.py).
Salida en la misma carpeta:
  - resumen_por_nivel.csv / .json  peticiones, fallos, p50/p95/p99, RPS y % de error con IC 95 % de Wilson,
                                   para el total (Aggregated) y para los turnos de chat (/message)
  - fallos_por_causa.csv           fallos agrupados por nivel, ruta y causa (llm_no_disponible = cuota de Groq)
  - grafico_latencia.png           p50 y p95 de los turnos de chat frente a usuarios
  - grafico_rps_fallos.png         RPS total y % de error (con IC 95 %) frente a usuarios

Uso: python analizar_locust.py <carpeta_resultados>
"""
from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path

RUTA_MENSAJE = "/api/ai/sessions/[id]/message"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    margen = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centro - margen), min(1.0, centro + margen))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def fila(usuarios: int, ambito: str, r: dict) -> dict:
    n, k = int(r["Request Count"]), int(r["Failure Count"])
    bajo, alto = wilson(k, n)
    return {"usuarios": usuarios, "ambito": ambito, "peticiones": n, "fallos": k,
            "p50_ms": num(r["50%"]), "p95_ms": num(r["95%"]), "p99_ms": num(r["99%"]),
            "media_ms": round(num(r["Average Response Time"]) or 0, 1), "max_ms": round(num(r["Max Response Time"]) or 0, 1),
            "rps": round(num(r["Requests/s"]) or 0, 3),
            "error_pct": round(100 * k / n, 2) if n else None,
            "error_ic95_bajo_pct": round(100 * bajo, 2), "error_ic95_alto_pct": round(100 * alto, 2)}


def main():
    carpeta = Path(sys.argv[1]).resolve()
    resumen, fallos = [], []
    for stats in sorted(carpeta.glob("nivel_*u_stats.csv")):
        usuarios = int(re.search(r"nivel_(\d+)u", stats.name).group(1))
        filas = list(csv.DictReader(stats.open(encoding="utf-8")))
        for r in filas:
            if r["Name"] == "Aggregated":
                resumen.append(fila(usuarios, "total", r))
            elif r["Name"] == RUTA_MENSAJE:
                resumen.append(fila(usuarios, "turnos_chat", r))
        archivo_fallos = stats.with_name(stats.name.replace("_stats.csv", "_failures.csv"))
        if archivo_fallos.exists():
            for r in csv.DictReader(archivo_fallos.open(encoding="utf-8")):
                error = r["Error"]
                causa = ("llm_no_disponible (cuota/proveedor Groq)" if "llm_no_disponible" in error else error)
                fallos.append({"usuarios": usuarios, "metodo": r["Method"], "ruta": r["Name"],
                               "causa": causa, "ocurrencias": int(r["Occurrences"])})
    resumen.sort(key=lambda f: (f["ambito"] != "total", f["usuarios"]))
    with (carpeta / "resumen_por_nivel.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(resumen[0]))
        w.writeheader()
        w.writerows(resumen)
    (carpeta / "resumen_por_nivel.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2) + "\n",
                                                    encoding="utf-8")
    with (carpeta / "fallos_por_causa.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["usuarios", "metodo", "ruta", "causa", "ocurrencias"])
        w.writeheader()
        w.writerows(fallos)
    for f in resumen:
        print(f)
    for f in fallos:
        print(f)
    graficos(carpeta, resumen)


def graficos(carpeta: Path, resumen: list[dict]):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    azul, naranja, texto, texto2, rejilla = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": texto2, "axes.labelcolor": texto,
                         "xtick.color": texto2, "ytick.color": texto2, "axes.spines.top": False,
                         "axes.spines.right": False})
    chat = [f for f in resumen if f["ambito"] == "turnos_chat"]
    total = [f for f in resumen if f["ambito"] == "total"]
    niveles = [f["usuarios"] for f in chat]

    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=150)
    for clave, color, nombre in (("p50_ms", azul, "p50"), ("p95_ms", naranja, "p95")):
        ys = [f[clave] / 1000 for f in chat]
        ax.plot(niveles, ys, color=color, linewidth=2, marker="o", markersize=7,
                markeredgecolor="white", markeredgewidth=2)
        ax.annotate(f"{nombre}  {ys[-1]:.1f} s", (niveles[-1], ys[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", color=texto)
    ax.set_xscale("log", base=2)
    ax.set_xticks(niveles, [str(n) for n in niveles])
    ax.set_xlim(niveles[0] * 0.8, niveles[-1] * 1.6)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color=rejilla)
    ax.set_xlabel("Usuarios concurrentes (estudiantes simulados)")
    ax.set_ylabel("Latencia del turno de chat (s)")
    ax.set_title("Latencia p50 y p95 de POST /api/ai/sessions/[id]/message", color=texto, loc="left")
    fig.text(0.01, 0.01, "Fuente: Locust 16/12/2026, backend local con Groq · nivel_XXu_stats.csv",
             color=texto2, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(carpeta / "grafico_latencia.png")
    plt.close(fig)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2), dpi=150)
    pos = range(len(total))
    a1.bar(pos, [f["rps"] for f in total], color=azul, width=0.6)
    for i, f in enumerate(total):
        a1.annotate(f"{f['rps']:.2f}", (i, f["rps"]), xytext=(0, 3), textcoords="offset points",
                    ha="center", color=texto, fontsize=9)
    a1.set_xticks(list(pos), [str(f["usuarios"]) for f in total])
    a1.set_xlabel("Usuarios concurrentes")
    a1.set_ylabel("Peticiones por segundo (todas las rutas)")
    a1.set_title("Caudal (RPS)", color=texto, loc="left")
    a1.grid(axis="y", color=rejilla)
    a1.set_axisbelow(True)

    errores = [f["error_pct"] or 0 for f in total]
    bajo = [e - f["error_ic95_bajo_pct"] for e, f in zip(errores, total)]
    alto = [f["error_ic95_alto_pct"] - e for e, f in zip(errores, total)]
    a2.errorbar(list(pos), errores, yerr=[bajo, alto], fmt="o", color=naranja, ecolor=texto2,
                elinewidth=1.2, capsize=4, markersize=7)
    for i, f in enumerate(total):
        a2.annotate(f"{errores[i]:.1f} % ({f['fallos']}/{f['peticiones']})", (i, errores[i]), xytext=(8, 0),
                    textcoords="offset points", va="center", color=texto, fontsize=8)
    a2.set_xticks(list(pos), [str(f["usuarios"]) for f in total])
    a2.set_xlim(-0.5, len(total) - 0.2)
    a2.set_ylim(bottom=0, top=max(5, max(f["error_ic95_alto_pct"] for f in total) * 1.15))
    a2.set_xlabel("Usuarios concurrentes")
    a2.set_ylabel("Peticiones fallidas (%)")
    a2.set_title("Tasa de error con IC 95 % (Wilson)", color=texto, loc="left")
    a2.grid(axis="y", color=rejilla)
    fig.text(0.01, 0.01, "Fuente: Locust 16/12/2026, backend local con Groq · nivel_XXu_stats.csv",
             color=texto2, fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(carpeta / "grafico_rps_fallos.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
