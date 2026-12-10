"""Consolida los 7 tipos de prueba en un formato común y arma el resumen grupal.

Lee los resultados de cada tipo y deja en resultados/:
- <tipo>.json y <tipo>.csv para los tipos que tienen su propio script (caja negra, end to end, agéntica y RAG);
- resumen_por_tipo.json y resumen_por_tipo.csv (una fila por tipo);
- G17_pruebas_por_tipo.png.

Fuentes:
- unitarias, integracion, funcionales y la parte local de rag: correr_por_tipo.py;
- caja negra: pruebas/43_caja_negra/resultados/<fecha>/resultados.json;
- end to end: pruebas/47_e2e/resultados/<fecha>/resultados.json;
- agéntica: pruebas/44_experimento_agentes/resultados/<fecha>/turnos.csv y resumen.json;
- rag (benchmark y juez): pruebas/38_ta024_metricas/resultados/rag/remoto_*.

Uso: backend\\.venv\\Scripts\\python.exe pruebas\\46_pruebas_por_tipo\\consolidar.py
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
PR = RAIZ / "pruebas"
SALIDA = Path(__file__).resolve().parent / "resultados"
CAMPOS = ["id", "tipo", "modulo", "nombre", "resultado", "duracion_s", "detalle"]
ORDEN = ["unitarias", "integracion", "funcionales", "caja_negra", "e2e", "agentica", "rag"]
NOMBRES = {"unitarias": "Pruebas unitarias", "integracion": "Pruebas de integración", "funcionales": "Pruebas funcionales",
           "caja_negra": "Pruebas de caja negra", "e2e": "Pruebas end to end (E2E)", "agentica": "Pruebas agénticas",
           "rag": "Pruebas RAG"}
OBJETIVOS = {"unitarias": "OE1, OE2, OE3", "integracion": "OE2, OE3, OE5", "funcionales": "OE1, OE3, OE5",
             "caja_negra": "OE2, OE4, OE5", "e2e": "OE4", "agentica": "OE2", "rag": "OE2"}
NEG = {"ambiguous", "absent", "protected", "public_context", "wrong_permission"}


def ultima(carpeta: Path, archivo: str) -> Path | None:
    candidatas = sorted(p for p in carpeta.glob(f"*/{archivo}"))
    return candidatas[-1] if candidatas else None


def guardar(tipo: str, filas: list[dict], meta: dict) -> dict:
    resumen = {"tipo": tipo, **meta, "pruebas": len(filas),
               "pasan": sum(f["resultado"] == "PASA" for f in filas),
               "fallan": sum(f["resultado"] == "FALLA" for f in filas),
               "bloqueadas": sum(f["resultado"] in ("BLOQUEADA", "NO EJECUTADO") for f in filas),
               "omitidas": sum(f["resultado"] == "OMITIDA" for f in filas),
               "duracion_s": round(sum(float(f["duracion_s"] or 0) for f in filas), 2)}
    (SALIDA / f"{tipo}.json").write_text(json.dumps({**resumen, "filas": filas}, ensure_ascii=False, indent=2), encoding="utf-8")
    with (SALIDA / f"{tipo}.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(filas)
    return resumen


def caja_negra():
    ruta = ultima(PR / "43_caja_negra" / "resultados", "resultados.json")
    d = json.loads(ruta.read_text(encoding="utf-8"))
    esc = {int(k): v for k, v in d["escenarios"].items()}
    filas = [{"id": f"E{r['escenario']}.C{r['condicion']}", "tipo": "caja_negra", "modulo": f"E{r['escenario']}. {esc[r['escenario']]}",
              "nombre": r["descripcion"], "resultado": r["resultado"], "duracion_s": round(r["duracion_ms"] / 1000, 2),
              "detalle": r["detalle"]} for r in d["resultados"]]
    return guardar("caja_negra", filas, {"herramienta": "Playwright 1.63.0 (Chromium) y API HTTP", "entorno": d["base_url"],
                                         "fecha": d["inicio"][:10], "fuente": str(ruta.relative_to(RAIZ))})


def e2e():
    ruta = ultima(PR / "47_e2e" / "resultados", "resultados.json")
    if not ruta:
        return None
    d = json.loads(ruta.read_text(encoding="utf-8"))
    rec = {int(k): v for k, v in d["recorridos"].items()}
    filas = [{"id": f"R{r['recorrido']}.{r['paso']}", "tipo": "e2e", "modulo": f"R{r['recorrido']}. {rec.get(r['recorrido'], '')}",
              "nombre": r["descripcion"], "resultado": r["resultado"], "duracion_s": round(r["duracion_ms"] / 1000, 2),
              "detalle": r["detalle"]} for r in d["filas"]]
    return guardar("e2e", filas, {"herramienta": "Playwright 1.63.0 (Chromium)", "entorno": d["base_url"],
                                  "fecha": d["inicio"][:10], "fuente": str(ruta.relative_to(RAIZ))})


def agentica():
    ruta = ultima(PR / "44_experimento_agentes" / "resultados", "turnos.csv")
    if not ruta:
        return None
    resumen = json.loads((ruta.parent / "resumen.json").read_text(encoding="utf-8"))
    filas = []
    for t in csv.DictReader(ruta.open(encoding="utf-8-sig")):
        evals = {k: t[k] for k in ("agente_correcto", "evidencia_autorizada", "recall_evidencia", "sin_fuga_diagnostico")
                 if t.get(k) not in ("", None)}
        if t.get("error"):
            res = "BLOQUEADA"
        else:
            res = "PASA" if all(float(v) >= 1 for v in evals.values()) else "FALLA"
        filas.append({"id": t["test_id"], "tipo": "agentica", "modulo": f"Agente {t.get('expected_agent') or t.get('agent') or '—'}",
                      "nombre": f"{t['scenario']}: {t['test_id']}", "resultado": res,
                      "duracion_s": t.get("latencia_s") or "",
                      "detalle": f"agente {t.get('agent')}; " + ", ".join(f"{k}={v}" for k, v in evals.items()) +
                                 (f"; error {t['error']}" if t.get("error") else "")})
    return guardar("agentica", filas, {"herramienta": "LangSmith (evaluate) y Groq", "entorno": "orquestador real, sesiones en memoria",
                                       "fecha": resumen["fecha"][:10], "fuente": str(ruta.parent.relative_to(RAIZ)),
                                       "experimento_langsmith": resumen.get("experimento_langsmith"),
                                       "metricas": resumen.get("metricas"), "por_rol": resumen.get("agente_correcto_por_rol")})


def rag():
    """Parte local (pytest de tests/rag) más una fila por consulta del benchmark remoto (k = 5)."""
    local = json.loads((SALIDA / "rag.json").read_text(encoding="utf-8")) if (SALIDA / "rag.json").exists() else {"filas": []}
    filas = [f for f in local["filas"] if not f["id"].startswith("benchmark::")]
    bench = PR / "38_ta024_metricas" / "resultados" / "rag" / "remoto_20261124_completo" / "queries.csv"
    for q in csv.DictReader(bench.open(encoding="utf-8-sig")):
        if q["k"] != "5":
            continue
        negativa = q["scenario"] in NEG
        ok = (q["abstention"] in ("1.0", "True", "1") if negativa else q["hit"] in ("1.0", "True", "1")) and q["security_failure"] != "True"
        filas.append({"id": f"benchmark::{q['test_id']}", "tipo": "rag", "modulo": f"Benchmark TA-023 · {q['specialty']}",
                      "nombre": f"{q['scenario']}: {q['query']}", "resultado": "PASA" if ok else "FALLA", "duracion_s": "",
                      "detalle": f"recall {q['recall'] or '—'}, hit {q['hit'] or '—'}, abstención {q['abstention'] or '—'}"})
    juez = PR / "38_ta024_metricas" / "resultados" / "rag" / "remoto_20261125_juez_llm" / "summary.csv"
    s = next(f for f in csv.DictReader(juez.open(encoding="utf-8-sig")) if f["specialty"] == "ALL" and f["k"] == "5")
    return guardar("rag", filas, {"herramienta": "pytest, evals TA-023 y RAGAS 0.4.3", "entorno": "local y Supabase pgvector",
                                  "fecha": "2026-11-24 y 2026-11-25", "fuente": "backend/tests/rag; resultados/rag/remoto_*",
                                  "metricas": {"recall@5": 0.9775, "hit@5": 1.0, "abstencion": 1.0,
                                               "faithfulness": round(float(s["ragas_faithfulness"]), 3),
                                               "response_relevancy": round(float(s["ragas_response_relevancy"]), 3)}})


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    resumenes = {}
    for tipo in ("unitarias", "integracion", "funcionales"):
        d = json.loads((SALIDA / f"{tipo}.json").read_text(encoding="utf-8"))
        d["bloqueadas"] = 0
        resumenes[tipo] = {k: v for k, v in d.items() if k != "filas"}
    for tipo, fn in (("caja_negra", caja_negra), ("e2e", e2e), ("agentica", agentica), ("rag", rag)):
        r = fn()
        resumenes[tipo] = r if r else {"tipo": tipo, "pruebas": 0, "pasan": 0, "fallan": 0, "bloqueadas": 0,
                                       "omitidas": 0, "duracion_s": 0, "estado": "pendiente"}
    tabla = []
    for t in ORDEN:
        r = resumenes[t]
        evaluadas = r["pruebas"] - r.get("bloqueadas", 0) - r.get("omitidas", 0)
        tabla.append({"tipo": NOMBRES[t], "clave": t, "objetivos": OBJETIVOS[t], "herramienta": r.get("herramienta", ""),
                      "pruebas": r["pruebas"], "pasan": r["pasan"], "fallan": r["fallan"],
                      "bloqueadas": r.get("bloqueadas", 0), "omitidas": r.get("omitidas", 0),
                      "pct_pasan_evaluadas": round(100 * r["pasan"] / evaluadas, 1) if evaluadas else None,
                      "duracion_s": r.get("duracion_s", 0), "fecha": str(r.get("fecha", ""))[:10], "fuente": r.get("fuente", "")})
    total = {k: sum(f[k] for f in tabla) for k in ("pruebas", "pasan", "fallan", "bloqueadas", "omitidas")}
    salida = {"fecha": datetime.now().isoformat(timespec="seconds"), "total": total, "por_tipo": tabla,
              "detalle_metricas": {t: resumenes[t].get("metricas") for t in ("agentica", "rag")}}
    (SALIDA / "resumen_por_tipo.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    with (SALIDA / "resumen_por_tipo.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(tabla[0]))
        w.writeheader()
        w.writerows(tabla)

    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    y = list(range(len(tabla)))[::-1]
    p = [f["pasan"] for f in tabla]
    fl = [f["fallan"] for f in tabla]
    bl = [f["bloqueadas"] + f["omitidas"] for f in tabla]
    ax.barh(y, p, color="#1baf7a", label="Pasan")
    ax.barh(y, fl, left=p, color="#eb6834", label="Fallan")
    ax.barh(y, bl, left=[a + b for a, b in zip(p, fl)], color="#eda100", label="Bloqueadas u omitidas")
    for yi, f in zip(y, tabla):
        etiqueta = f"{f['pasan']}/{f['pruebas']}" + (f" ({f['pct_pasan_evaluadas']} % de las evaluadas)" if f["pct_pasan_evaluadas"] is not None else " (pendiente)")
        ax.text(f["pruebas"] * 1.01 + 2, yi, etiqueta, va="center", fontsize=8.5, color="#52514e")
    ax.set_yticks(y, [f["tipo"] for f in tabla])
    ax.set_xscale("symlog", linthresh=10)
    ax.set_xlabel("Pruebas (escala logarítmica)")
    ax.set_xlim(0, max(f["pruebas"] for f in tabla) * 6)
    ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(f"Pruebas por tipo: {total['pasan']} de {total['pruebas']} pasan", loc="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(SALIDA / "G17_pruebas_por_tipo.png", dpi=160)
    plt.close(fig)
    for f in tabla:
        print(f"{f['tipo']:28s} {f['pasan']:4d}/{f['pruebas']:<4d} fallan {f['fallan']:3d}  bloqueadas {f['bloqueadas']:3d}  "
              f"omitidas {f['omitidas']:3d}  {f['pct_pasan_evaluadas']}")
    print("TOTAL", total)


if __name__ == "__main__":
    main()
