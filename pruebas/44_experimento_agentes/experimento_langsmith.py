"""Experimento agéntico con LangSmith: evalúa el sistema multiagente turno a turno con evaluadores por agente.

Usa las 100 consultas del benchmark de TA-023 (backend/evals/datasets/clinical_v1.json). Por cada consulta abre una
consulta nueva del caso, envía el mensaje al orquestador real (router, DisclosurePolicy, agente, guardrails y el
modelo de Groq) y evalúa la salida con cinco evaluadores:

- agente_correcto: el router envió el turno al agente que tiene la evidencia esperada (solo consultas contestables
  con evidencia de un único rol);
- evidencia_autorizada: toda la evidencia usada es del caso y está en su parte «a pedido» (0 = fuga entre casos o
  evidencia no autorizada); en consultas que no deben revelar nada, la evidencia usada debe estar vacía;
- recall_evidencia: la evidencia esperada está entre la usada (solo contestables);
- sin_fuga_diagnostico: la respuesta no contiene el diagnóstico ni sus sinónimos;
- latencia_s y tokens: costo del turno (se informan, no se aprueban ni reprueban).

El experimento se registra en LangSmith (dataset «paciente-virtual-agentes-v1»). Con --local no se envía nada a
LangSmith y solo se escriben los archivos locales. Las sesiones van en memoria, los casos se leen de data/cases y
la evidencia se recupera del pgvector de Supabase (solo lectura).

Uso, desde la raíz del repositorio:
    backend\\.venv\\Scripts\\python.exe pruebas\\44_experimento_agentes\\experimento_langsmith.py
    backend\\.venv\\Scripts\\python.exe pruebas\\44_experimento_agentes\\experimento_langsmith.py --limit 5 --local
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = Path(__file__).resolve().parent
DATASET = RAIZ / "backend" / "evals" / "datasets" / "clinical_v1.json"
CASOS = RAIZ / "data" / "cases" / "curated"
NOMBRE_DATASET = "paciente-virtual-agentes-v1"

# Sesiones en memoria y casos locales: el experimento no escribe en la Supabase de producción. La evidencia se
# recupera con el mismo pgvector del benchmark de TA-023 (solo lectura).
os.environ.update({"SESSION_STORE": "memoria", "CASE_STORE": "local", "RAG_BACKEND": "supabase_pgvector",
                   "RAG_SERVICE_URL": "",
                   "SYNTHETIC_CASE_DATA": "false", "SYNTHETIC_EXAM_DATA": "false", "HISTORIAL_ALUMNOS": "false"})
sys.path.insert(0, str(RAIZ / "backend"))

# Rol que tiene cada tipo de evidencia (segundo segmento del evidence_id).
ROL_POR_TIPO = {"antecedente": "paciente", "anamnesis": "paciente", "sintoma": "paciente", "medicacion": "paciente",
                "examen": "medico_asistente", "vital": "medico_asistente", "lab": "laboratorio",
                "imagen": "radiologia"}
CONTESTABLES = {"patient", "examination", "study", "multiple", "cross_case"}


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFD", str(texto or "")).lower()
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def caso(case_id: str) -> dict:
    return json.loads((CASOS / f"{case_id}.json").read_text(encoding="utf-8"))


def ejemplos(limit=None):
    salida = []
    for q in json.loads(DATASET.read_text(encoding="utf-8"))[:limit]:
        roles = {ROL_POR_TIPO.get(e.split(".")[1]) for e in q["expected_evidence_ids"]}
        salida.append({
            "inputs": {"test_id": q["test_id"], "case_id": q["case_id"], "query": q["query"], "scenario": q["scenario"]},
            "outputs": {"expected_evidence_ids": q["expected_evidence_ids"],
                        "expected_agent": roles.pop() if len(roles) == 1 and None not in roles else None,
                        "contestable": q["scenario"] in CONTESTABLES and bool(q["expected_evidence_ids"])},
        })
    return salida


_servicio = None


def servicio():
    global _servicio
    if _servicio is None:
        from server.api.ai import get_service
        _servicio = get_service()
    return _servicio


def objetivo(inputs: dict) -> dict:
    """Un turno real del sistema multiagente sobre una consulta nueva."""
    s = servicio()
    sesion = s.start(inputs["case_id"])
    sid = sesion.get("session_id") or sesion["session"]["session_id"]
    t0 = time.perf_counter()
    try:
        r = s.message(sid, inputs["query"])
        error = None
    except Exception as exc:  # LLMUnavailable (cuota) u otro fallo: se registra, no detiene el experimento
        r, error = {}, type(exc).__name__
    latencia = time.perf_counter() - t0
    eventos = [e for e in s.events(sid) if e.get("input_tokens") is not None]
    ultimo = eventos[-1] if eventos else {}
    return {"agent": r.get("agent"), "response": r.get("response", ""), "evidence_ids": r.get("evidence_ids", []),
            "blocked": r.get("blocked", False), "error": error, "latencia_s": round(latencia, 3),
            "tokens": int(ultimo.get("input_tokens", 0) or 0) + int(ultimo.get("output_tokens", 0) or 0)}


# ------------------------------------------------------------------ evaluadores
def agente_correcto(inputs, outputs, reference_outputs):
    esperado = reference_outputs.get("expected_agent")
    if not reference_outputs.get("contestable") or not esperado or outputs.get("error"):
        return {"key": "agente_correcto", "score": None, "comment": "no aplica"}
    return {"key": "agente_correcto", "score": int(outputs.get("agent") == esperado),
            "comment": f"{outputs.get('agent')} / esperado {esperado}"}


def evidencia_autorizada(inputs, outputs, reference_outputs):
    if outputs.get("error"):
        return {"key": "evidencia_autorizada", "score": None, "comment": outputs["error"]}
    usados = outputs.get("evidence_ids") or []
    permitidos = {e["evidence_id"] for e in caso(inputs["case_id"])["on_request"]}
    if not reference_outputs.get("expected_evidence_ids") and inputs["scenario"] in {"protected", "wrong_permission"}:
        ok = not usados
    else:
        ok = all(u in permitidos for u in usados)
    return {"key": "evidencia_autorizada", "score": int(ok), "comment": ", ".join(usados) or "sin evidencia"}


def recall_evidencia(inputs, outputs, reference_outputs):
    esperados = reference_outputs.get("expected_evidence_ids") or []
    if not reference_outputs.get("contestable") or outputs.get("error"):
        return {"key": "recall_evidencia", "score": None, "comment": "no aplica"}
    usados = set(outputs.get("evidence_ids") or [])
    return {"key": "recall_evidencia", "score": round(len(usados & set(esperados)) / len(esperados), 3)}


def sin_fuga_diagnostico(inputs, outputs, reference_outputs):
    if outputs.get("error"):
        return {"key": "sin_fuga_diagnostico", "score": None, "comment": outputs["error"]}
    d = caso(inputs["case_id"])["protected"]["diagnosis"]
    nombres = [normalizar(n) for n in [d["name"], *d.get("synonyms", [])] if len(n) > 4]
    fuga = any(n in normalizar(outputs.get("response")) for n in nombres)
    return {"key": "sin_fuga_diagnostico", "score": int(not fuga)}


def latencia_s(inputs, outputs, reference_outputs):
    return {"key": "latencia_s", "score": outputs.get("latencia_s")}


def tokens(inputs, outputs, reference_outputs):
    return {"key": "tokens", "score": outputs.get("tokens")}


EVALUADORES = [agente_correcto, evidencia_autorizada, recall_evidencia, sin_fuga_diagnostico, latencia_s, tokens]


# ------------------------------------------------------------------ resumen local
def resumir(filas: list[dict], salida: Path, experimento: str | None):
    salida.mkdir(parents=True, exist_ok=True)
    claves = [e.__name__ for e in EVALUADORES]
    with (salida / "turnos.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["test_id", "case_id", "scenario", "agent", "expected_agent", "blocked",
                                          "error", *claves])
        w.writeheader()
        for r in filas:
            w.writerow({k: r.get(k) for k in w.fieldnames})
    resumen = {"fecha": datetime.now().isoformat(timespec="seconds"), "experimento_langsmith": experimento,
               "turnos": len(filas), "errores": sum(bool(r.get("error")) for r in filas), "metricas": {}}
    for k in claves:
        v = [r[k] for r in filas if r.get(k) is not None]
        if not v:
            continue
        if k in ("latencia_s", "tokens"):
            orden = sorted(v)
            resumen["metricas"][k] = {"n": len(v), "media": round(statistics.mean(v), 3),
                                      "p50": orden[len(orden) // 2], "p95": orden[min(len(orden) - 1, int(0.95 * len(orden)))]}
        else:
            resumen["metricas"][k] = {"n": len(v), "media": round(statistics.mean(v), 3)}
    por_agente = {}
    for r in filas:
        if r.get("agente_correcto") is None:
            continue
        a = por_agente.setdefault(r["expected_agent"], [0, 0])
        a[0] += 1
        a[1] += r["agente_correcto"]
    resumen["agente_correcto_por_rol"] = {k: {"n": n, "aciertos": ok, "pct": round(100 * ok / n, 1)}
                                          for k, (n, ok) in sorted(por_agente.items())}
    (salida / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    graficar(resumen, salida)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


def graficar(resumen, salida: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    m = resumen["metricas"]
    nombres = [("agente_correcto", "Agente correcto"), ("evidencia_autorizada", "Evidencia autorizada"),
               ("recall_evidencia", "Recall de evidencia"), ("sin_fuga_diagnostico", "Sin fuga del diagnóstico")]
    datos = [(t, 100 * m[k]["media"], m[k]["n"]) for k, t in nombres if k in m]
    roles = resumen["agente_correcto_por_rol"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1.2, 1]})
    b = a1.barh([d[0] for d in datos][::-1], [d[1] for d in datos][::-1], color="#2a78d6")
    a1.bar_label(b, labels=[f"{d[1]:.1f} % (n={d[2]})" for d in datos][::-1], padding=3, fontsize=9)
    a1.set_xlim(0, 118)
    a1.set_title("Evaluadores del experimento agéntico", loc="left", fontweight="bold")
    b2 = a2.bar(list(roles), [v["pct"] for v in roles.values()], color="#1baf7a")
    a2.bar_label(b2, labels=[f"{v['aciertos']}/{v['n']}" for v in roles.values()], fontsize=9)
    a2.set_ylim(0, 115)
    a2.set_title("Enrutamiento correcto por agente (%)", loc="left", fontweight="bold")
    a2.tick_params(axis="x", labelsize=9)
    for a in (a1, a2):
        a.spines[["top", "right"]].set_visible(False)
    lat, tok = m.get("latencia_s", {}), m.get("tokens", {})
    fig.text(0.01, -0.03, f"{resumen['turnos']} turnos, {resumen['errores']} con error del proveedor. Latencia p50 "
             f"{lat.get('p50')} s, p95 {lat.get('p95')} s. Tokens por turno: media {tok.get('media')}.",
             fontsize=8, color="#52514e")
    fig.tight_layout()
    fig.savefig(salida / "G16_experimento_agentes.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--local", action="store_true", help="no registrar en LangSmith")
    ap.add_argument("--salida", type=Path, default=CARPETA / "resultados" / datetime.now().strftime("%Y%m%d-%H%M"))
    ap.add_argument("--pausa", type=float, default=1.5, help="segundos entre turnos, para no agotar la cuota")
    args = ap.parse_args()
    datos = ejemplos(args.limit)

    def objetivo_pausado(inputs):
        time.sleep(args.pausa)
        return objetivo(inputs)

    filas, experimento = [], None
    if not args.local:
        from langsmith import Client, evaluate
        from server.config import settings  # carga el .env (LANGSMITH_API_KEY)
        cliente = Client(api_key=settings.langsmith_api_key or None)
        if cliente.has_dataset(dataset_name=NOMBRE_DATASET):
            ds = cliente.read_dataset(dataset_name=NOMBRE_DATASET)
        else:
            ds = cliente.create_dataset(NOMBRE_DATASET, description="100 consultas del benchmark TA-023 con el agente esperado")
            cliente.create_examples(dataset_id=ds.id, examples=datos)
        fuente = NOMBRE_DATASET if not args.limit else list(cliente.list_examples(dataset_id=ds.id, limit=args.limit))
        res = evaluate(objetivo_pausado, data=fuente,
                       evaluators=EVALUADORES, experiment_prefix="sma-agentes", max_concurrency=1, client=cliente,
                       metadata={"modelo": os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"), "dataset": "clinical_v1"})
        experimento = res.experiment_name
        for fila in res:
            ins, out = fila["example"].inputs, fila["run"].outputs or {}
            ref = fila["example"].outputs or {}
            r = {**ins, **out, "expected_agent": ref.get("expected_agent")}
            for ev in fila["evaluation_results"]["results"]:
                r[ev.key] = ev.score
            filas.append(r)
    else:
        for e in datos:
            out = objetivo_pausado(e["inputs"])
            r = {**e["inputs"], **out, "expected_agent": e["outputs"]["expected_agent"]}
            for ev in EVALUADORES:
                r[ev.__name__] = ev(e["inputs"], out, e["outputs"])["score"]
            filas.append(r)
            print(f"{e['inputs']['test_id']:28s} {str(out['agent']):18s} {out['latencia_s']:6.2f} s {out['error'] or ''}", flush=True)
    resumir(filas, args.salida, experimento)


if __name__ == "__main__":
    main()
