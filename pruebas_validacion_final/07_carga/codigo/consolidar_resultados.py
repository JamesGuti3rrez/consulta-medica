"""Consolida las tres repeticiones del arnés TA-024 (09/12/2026) en los archivos que cita el informe PDF.

Lee resultados/carga_resumen_validacion_final_r{1,2,3}.csv y carga_consola_validacion_final.txt y escribe:
  - resultados/consolidado.json   por concurrencia: turnos, errores, IC 95 % de Wilson del total y rango
                                  (mín–máx) de p50, p95 y turnos/min entre repeticiones
  - resultados/terminal_carga.png salida de consola de las tres repeticiones renderizada como imagen

Uso desde la raíz: backend/.venv/Scripts/python.exe pruebas_validacion_final/07_carga/codigo/consolidar_resultados.py
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "resultados"


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - m), min(1.0, c + m))


def main():
    filas = []
    for r in (1, 2, 3):
        with (RES / f"carga_resumen_validacion_final_r{r}.csv").open(encoding="utf-8-sig") as f:
            filas += [{**x, "rep": r} for x in csv.DictReader(f)]
    niveles = []
    for c in sorted({int(x["concurrencia"]) for x in filas}):
        g = [x for x in filas if int(x["concurrencia"]) == c]
        enviados = sum(int(x["turnos_enviados"]) for x in g)
        errores = sum(int(x["errores"]) for x in g)
        bajo, alto = wilson(errores, enviados)
        rango = lambda k: [min(float(x[k]) for x in g), max(float(x[k]) for x in g)]
        niveles.append({"concurrencia": c, "repeticiones": len(g), "turnos_enviados": enviados,
                        "turnos_ok": sum(int(x["turnos_ok"]) for x in g), "errores": errores,
                        "tasa_error_ic95": [round(bajo, 4), round(alto, 4)],
                        "lat_p50_ms_rango": rango("lat_p50_ms"), "lat_p95_ms_rango": rango("lat_p95_ms"),
                        "turnos_min_rango": rango("throughput_turnos_min")})
    total_env = sum(n["turnos_enviados"] for n in niveles)
    total_err = sum(n["errores"] for n in niveles)
    datos = {"fuente": [f"carga_resumen_validacion_final_r{r}.csv" for r in (1, 2, 3)],
             "corrida": "09/12/2026 · arnés TA-024 (httpx + asyncio) · modelo sustituido por reglas",
             "total": {"turnos_enviados": total_env, "turnos_ok": total_env - total_err, "errores": total_err,
                       "tasa_error_ic95": [round(v, 4) for v in wilson(total_err, total_env)]},
             "niveles": niveles}
    (RES / "consolidado.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    lineas = ["PS C:\\r\\cm\\pruebas\\38_ta024_metricas\\codigo> # carga_consola_validacion_final.txt"] + \
        (RES / "carga_consola_validacion_final.txt").read_text(encoding="utf-8").rstrip().splitlines()
    fig = plt.figure(figsize=(12, 0.2 * len(lineas) + 0.4), dpi=130)
    fig.patch.set_facecolor("#012456")
    fig.text(0.01, 0.985, "\n".join(lineas), va="top", ha="left", family="monospace", fontsize=8.5, color="#eeedf0")
    fig.savefig(RES / "terminal_carga.png", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(json.dumps(datos["total"], ensure_ascii=False))


if __name__ == "__main__":
    main()
