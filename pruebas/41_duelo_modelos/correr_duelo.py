"""Duelo entre modelos: el mismo benchmark de 100 consultas (TA-023) con distintos modelos generadores.

Solo cambia el modelo que redacta las respuestas (GROQ_MODEL). El recuperador, los casos, el dataset y el juez
(RAGAS_MODEL) son los mismos para todos, así las diferencias se deben al modelo. Cada modelo escribe en su propia
carpeta de resultados; si una carpeta ya tiene resultados, ese modelo se salta (permite retomar tras un corte).

Usa las mismas claves de Groq que producción: correrlo cuando no haya otra medición contra Vercel en curso.

Uso, desde la raíz del repositorio:
    backend\\.venv\\Scripts\\python.exe pruebas\\41_duelo_modelos\\correr_duelo.py
    backend\\.venv\\Scripts\\python.exe pruebas\\41_duelo_modelos\\correr_duelo.py --limit 2 --salida <carpeta>  # ensayo
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
BACKEND = RAIZ / "backend"
PYTHON = BACKEND / ".venv" / "Scripts" / "python.exe"
CARPETA = Path(__file__).resolve().parent / "resultados"

MODELOS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"]
JUEZ = "openai/gpt-oss-120b"


def slug(modelo: str) -> str:
    return modelo.replace("/", "__")


def modelos_disponibles() -> set[str]:
    sys.path.insert(0, str(BACKEND))
    import httpx
    from server.config import settings
    claves = getattr(settings, "groq_api_keys", None) or [settings.groq_api_key]
    r = httpx.get(settings.groq_base_url.rstrip("/") + "/models",
                  headers={"Authorization": f"Bearer {claves[0]}"}, timeout=30)
    r.raise_for_status()
    return {m["id"] for m in r.json().get("data", [])}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modelos", nargs="+", default=MODELOS)
    ap.add_argument("--juez", default=JUEZ)
    ap.add_argument("--limit", type=int, help="solo las primeras N consultas (ensayo)")
    ap.add_argument("--dataset", type=Path, help="otro conjunto de consultas (p. ej. dataset_contestables_50.json)")
    ap.add_argument("--salida", type=Path, default=CARPETA)
    ap.add_argument("--pausa", type=float, default=120, help="segundos entre modelos, para que se recupere la cuota")
    args = ap.parse_args()

    args.salida = args.salida.resolve()   # el subproceso corre desde backend/
    disponibles = modelos_disponibles()
    args.salida.mkdir(parents=True, exist_ok=True)
    bitacora = args.salida / "bitacora_duelo.txt"
    for i, modelo in enumerate(args.modelos):
        destino = args.salida / slug(modelo)
        if modelo not in disponibles:
            print(f"[SALTA] {modelo}: Groq ya no lo ofrece", flush=True)
            continue
        if destino.exists() and any(destino.iterdir()):
            print(f"[SALTA] {modelo}: ya tiene resultados en {destino}", flush=True)
            continue
        entorno = dict(os.environ, GROQ_MODEL=modelo, RAGAS_MODEL=args.juez, PYTHONIOENCODING="utf-8")
        orden = [str(PYTHON), "-m", "evals", "--k", "3", "5", "--ragas", "llm", "--generate-responses",
                 "--output", str(destino)]
        if args.limit:
            orden += ["--limit", str(args.limit)]
        if args.dataset:
            orden += ["--dataset", str(args.dataset.resolve())]
        inicio = datetime.now()
        print(f"[{inicio:%H:%M:%S}] {modelo} (juez {args.juez})", flush=True)
        t0 = time.perf_counter()
        r = subprocess.run(orden, cwd=BACKEND, env=entorno)
        minutos = (time.perf_counter() - t0) / 60
        with bitacora.open("a", encoding="utf-8") as f:
            f.write(f"{inicio.isoformat(timespec='seconds')}\t{modelo}\tjuez={args.juez}\tcodigo={r.returncode}"
                    f"\tminutos={minutos:.1f}\n")
        if i < len(args.modelos) - 1:
            time.sleep(args.pausa)
    print("Listo. Comparativa: backend\\.venv\\Scripts\\python.exe pruebas\\41_duelo_modelos\\comparar.py", flush=True)


if __name__ == "__main__":
    main()
