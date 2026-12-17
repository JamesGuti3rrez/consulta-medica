"""¿Un turno normal del servidor deja traza en LangSmith? Levanta server.main:app con uvicorn (casos locales, sesiones en
memoria, RAG local, LANGSMITH_TRACING=true), envía UN turno de chat como invitado y busca la corrida «sma_turn» en
el proyecto paciente-virtual-sma (el que usa el servidor por defecto). Hace una sola llamada al LLM.

    backend\\.venv\\Scripts\\python.exe pruebas_validacion_final\\10_comparacion_y_ataques\\codigo\\verificar_traza_servidor.py --salida <carpeta>
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[3]
PROYECTO = "paciente-virtual-sma"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--puerto", type=int, default=8765)
    ap.add_argument("--env", type=Path)
    args = ap.parse_args()
    from dotenv import load_dotenv
    env = dict(os.environ, CASE_STORE="local", SESSION_STORE="memoria", RAG_BACKEND="local", RAG_SERVICE_URL="",
               SYNTHETIC_CASE_DATA="false", SYNTHETIC_EXAM_DATA="false", HISTORIAL_ALUMNOS="false",
               LANGSMITH_TRACING="true", LANGSMITH_PROJECT=PROYECTO,
               AI_TRACE_PATH=str(args.salida / "traza_local_servidor.jsonl"))
    for ruta in [args.env, RAIZ / ".env"]:
        if ruta and ruta.exists():
            from dotenv import dotenv_values
            for k, v in dotenv_values(ruta).items():
                env.setdefault(k, v or "")
    load_dotenv(args.env or RAIZ / ".env", override=False)  # para el cliente de LangSmith de este proceso
    comando = [sys.executable, "-m", "uvicorn", "server.main:app", "--host", "127.0.0.1", "--port", str(args.puerto)]
    inicio = datetime.now(timezone.utc)
    log = (args.salida / "servidor_uvicorn.log").open("w", encoding="utf-8")
    proc = subprocess.Popen(comando, cwd=RAIZ / "backend", env=env, stdout=log, stderr=subprocess.STDOUT)
    resultado = {"fecha": datetime.now().isoformat(timespec="seconds"), "comando_servidor": " ".join(comando[1:]),
                 "variables": {k: env[k] for k in ("CASE_STORE", "SESSION_STORE", "RAG_BACKEND", "LANGSMITH_TRACING",
                                                    "LANGSMITH_PROJECT")},
                 "proyecto_langsmith": PROYECTO}
    try:
        base = f"http://127.0.0.1:{args.puerto}"
        for _ in range(60):
            try:
                if httpx.get(base + "/api/ai/status", timeout=5).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(1)
        estado = httpx.get(base + "/api/ai/status", timeout=10).json()
        resultado["status"] = {k: estado.get(k) for k in ("llm_mode", "case_store", "session_store", "langsmith_enabled",
                                                           "retrieval_mode")}
        s = httpx.post(base + "/api/ai/sessions", json={"case_id": "MED-007"}, timeout=30).json()
        sid, token = s["session_id"], s["session_token"]
        t0 = time.perf_counter()
        r = httpx.post(f"{base}/api/ai/sessions/{sid}/message", json={"message": "¿Desde cuándo tiene la molestia?"},
                       headers={"X-Session-Token": token}, timeout=60)
        resultado["turno"] = {"http": r.status_code, "latencia_s": round(time.perf_counter() - t0, 2),
                              "agente": r.json().get("agent") if r.status_code == 200 else None,
                              "session_id": sid}
        time.sleep(15)  # el cliente de LangSmith envía en segundo plano
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
    from langsmith import Client
    cliente = Client(api_key=os.getenv("LANGSMITH_API_KEY") or None)
    encontradas = []
    for intento in range(6):
        try:
            corridas = list(cliente.list_runs(project_name=PROYECTO, start_time=inicio - timedelta(seconds=5), limit=20))
        except Exception as exc:
            resultado["error_langsmith"] = f"{type(exc).__name__}: {str(exc)[:200]}"
            corridas = []
        resultado["corridas_en_el_proyecto_desde_el_inicio"] = len(corridas)
        encontradas = [c for c in corridas if c.name == "sma_turn"
                       and (c.extra or {}).get("metadata", {}).get("session_id") == resultado.get("turno", {}).get("session_id")]
        if encontradas:
            break
        time.sleep(10)
    resultado["traza_encontrada"] = bool(encontradas)
    resultado["corridas_sma_turn_en_el_proyecto_desde_el_inicio"] = len(encontradas)
    if encontradas:
        c = encontradas[0]
        resultado["traza"] = {"id": str(c.id), "nombre": c.name, "inicio": str(c.start_time)}
        try:
            resultado["traza"]["url"] = cliente.get_run_url(run=c, project_name=PROYECTO)
        except Exception:
            pass
    (args.salida / "verificacion_traza_servidor.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2),
                                                                  encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
