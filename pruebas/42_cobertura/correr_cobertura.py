"""Ejecuta la suite del backend con cobertura y conserva una corrida fechada.

Uso desde la raíz del repositorio: npm run test:coverage
Requiere `npm install` (PGlite para tests/groups) y los extras dev,evals de backend:
    npm install
    npm run setup -- --extras dev,evals
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
RUNS = Path(__file__).resolve().parent / "resultados"


def main() -> int:
    stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
    output = RUNS / stamp
    suffix = 1
    while output.exists():
        output = RUNS / f"{stamp}_{suffix:02d}"
        suffix += 1
    output.mkdir(parents=True)

    junit = output / "junit.xml"
    coverage_json = output / "cobertura.json"
    html = output / "html"
    command = [
        sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
        "--tb=short", "-rs", f"--basetemp={output / 'pytest-tmp'}",
        f"--junitxml={junit}",
        "--cov=server", "--cov=case_preparation", "--cov=evals",
        "--cov-report=term-missing",
        f"--cov-report=json:{coverage_json}", f"--cov-report=html:{html}",
        "tests",
    ]
    env = dict(os.environ)
    env.update({
        "PYTHONIOENCODING": "utf-8", "LANGSMITH_TRACING": "false",
        "LANGSMITH_TRACING_V2": "false", "LANGCHAIN_TRACING_V2": "false",
        "LANGCHAIN_TRACING": "false",
        "RAGAS_DO_NOT_TRACK": "true",
        # Keep any pre-existing backend/.coverage file untouched.
        "COVERAGE_FILE": str(output / ".coverage"),
    })
    log_path = output / "pytest.txt"
    print(f"Cobertura de backend · {stamp}")
    print(f"Salida: {output.relative_to(ROOT)}")
    print("Ejecutando pytest con stores locales y configuración aislada por backend/tests/conftest.py…")
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            command, cwd=BACKEND, env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
        )
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
        pytest_status = process.wait()

    if coverage_json.exists() and junit.exists():
        matrix_command = [
            sys.executable, str(Path(__file__).with_name("matriz_modulos.py")),
            "--input-dir", str(output), "--output-dir", str(output),
        ]
        matrix_status = subprocess.run(matrix_command, cwd=ROOT, env=env).returncode
    else:
        print("No se generaron los artefactos de cobertura; revisa pytest.txt.")
        matrix_status = 1

    print(f"Artefactos: {output.relative_to(ROOT)}")
    return pytest_status or matrix_status


if __name__ == "__main__":
    raise SystemExit(main())
