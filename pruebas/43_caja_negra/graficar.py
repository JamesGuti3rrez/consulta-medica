"""Cuadro de resultados y gráficos de la suite de caja negra.

Lee resultados.json de una ejecución de caja_negra.cjs y escribe, en la misma carpeta:
- cuadro_resultados.md: una fila por escenario (condiciones, pasan, fallan, % y tiempo) y el detalle por condición;
- G14_caja_negra_por_escenario.png: condiciones que pasan y fallan por escenario;
- G15_caja_negra_tiempos.png: tiempo de ejecución de cada condición.

Uso: backend\\.venv\\Scripts\\python.exe pruebas\\43_caja_negra\\graficar.py pruebas\\43_caja_negra\\resultados\\20261125
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PASA, FALLA, BLOQ, TINTA2, REJILLA = "#1baf7a", "#eb6834", "#eda100", "#52514e", "#e4e3df"
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlelocation": "left", "axes.titleweight": "bold"})


def main(carpeta: Path):
    datos = json.loads((carpeta / "resultados.json").read_text(encoding="utf-8"))
    filas = datos["resultados"]
    nombres = {int(k): v for k, v in datos["escenarios"].items()}
    por = defaultdict(list)
    for f in filas:
        por[f["escenario"]].append(f)

    total = len(filas)
    pasan = sum(f["resultado"] == "PASA" for f in filas)
    bloq = sum(f["resultado"] == "BLOQUEADA" for f in filas)
    fallan = total - pasan - bloq
    md = [f"# Pruebas de caja negra · resultados", "",
          f"Sitio probado: {datos['base_url']}. Ejecución del {datos['inicio'][:19].replace('T', ' ')} UTC "
          f"al {datos['fin'][:19].replace('T', ' ')} UTC.", "",
          f"**{pasan} de {total} condiciones pasan ({100 * pasan / total:.1f} %), {fallan} fallan y {bloq} quedaron "
          f"bloqueadas por la cuota del modelo de lenguaje (503).** Limpieza: "
          f"{datos['limpieza']['cuentas']} cuentas temporales y {datos['limpieza']['sesiones']} sesiones borradas.", "",
          "| Escenario | Condiciones | Pasan | Fallan | Bloqueadas | % que pasa | Tiempo (s) |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for e in sorted(por):
        fs = por[e]
        p = sum(f["resultado"] == "PASA" for f in fs)
        b = sum(f["resultado"] == "BLOQUEADA" for f in fs)
        md.append(f"| {e}. {nombres[e]} | {len(fs)} | {p} | {len(fs) - p - b} | {b} | {100 * p / len(fs):.0f} % | "
                  f"{sum(f['duracion_ms'] for f in fs) / 1000:.1f} |")
    md.append(f"| **Total** | **{total}** | **{pasan}** | **{fallan}** | **{bloq}** | **{100 * pasan / total:.1f} %** | "
              f"**{sum(f['duracion_ms'] for f in filas) / 1000:.1f}** |")
    md += ["", "## Detalle por condición", "", "| Esc. | Cond. | Comprobación | Resultado | ms | Observado |",
           "|---:|---:|---|---|---:|---|"]
    for f in filas:
        md.append(f"| {f['escenario']} | {f['condicion']} | {f['descripcion']} | {f['resultado']} | {f['duracion_ms']} | "
                  f"{f['detalle'].replace('|', '/')} |")
    (carpeta / "cuadro_resultados.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # Pasan y fallan por escenario.
    esc = sorted(por)
    etiquetas = [f"E{e}. {nombres[e][:38]}{'…' if len(nombres[e]) > 38 else ''}" for e in esc]
    p = [sum(f["resultado"] == "PASA" for f in por[e]) for e in esc]
    bl = [sum(f["resultado"] == "BLOQUEADA" for f in por[e]) for e in esc]
    fl = [len(por[e]) - p[i] - bl[i] for i, e in enumerate(esc)]
    fig, ax = plt.subplots(figsize=(10, 0.5 * len(esc) + 1.5))
    y = range(len(esc))[::-1]
    ax.barh(list(y), p, color=PASA, label="Pasa")
    ax.barh(list(y), fl, left=p, color=FALLA, label="Falla")
    ax.barh(list(y), bl, left=[a + b for a, b in zip(p, fl)], color=BLOQ, label="Bloqueada (503 cuota)")
    for yi, a, b, c in zip(y, p, fl, bl):
        ax.text(a + b + c + 0.1, yi, f"{a}/{a + b + c}", va="center", fontsize=9, color=TINTA2)
    ax.set_yticks(list(y), etiquetas)
    ax.set_xlabel("Condiciones")
    ax.set_xlim(0, max(len(por[e]) for e in esc) + 1.2)
    ax.legend(loc="lower right", frameon=False)
    ax.set_title(f"Caja negra: {pasan} de {total} condiciones pasan ({100 * pasan / total:.1f} %)")
    fig.tight_layout()
    fig.savefig(carpeta / "G14_caja_negra_por_escenario.png", dpi=160)
    plt.close(fig)

    # Tiempo por condición.
    fig, ax = plt.subplots(figsize=(11, 4.2))
    x = range(len(filas))
    ax.bar(list(x), [f["duracion_ms"] / 1000 for f in filas],
           color=[{"PASA": PASA, "BLOQUEADA": BLOQ}.get(f["resultado"], FALLA) for f in filas])
    ax.set_xticks(list(x), [f"{f['escenario']}.{f['condicion']}" for f in filas], rotation=90, fontsize=8)
    ax.set_ylabel("Segundos")
    ax.grid(axis="y", color=REJILLA)
    ax.set_axisbelow(True)
    ax.set_title("Tiempo de ejecución por condición (escenario.condición)")
    fig.tight_layout()
    fig.savefig(carpeta / "G15_caja_negra_tiempos.png", dpi=160)
    plt.close(fig)
    print("\n".join(md[:16]))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
