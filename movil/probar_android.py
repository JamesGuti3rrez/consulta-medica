"""Pruebas del cliente Android en un teléfono o emulador conectado por adb.

Levanta el backend local (casos locales, sesiones en memoria, sin Groq ni Supabase), lo publica en el
dispositivo con «adb reverse» para que la app lo abra en http://127.0.0.1:PUERTO/ y ejecuta las pruebas
instrumentadas (MainActivityTest, A-01 a A-08). Guarda el resultado en movil/resultados/AAAAMMDD/.

Uso, desde la raíz del repositorio:

    python movil/probar_android.py                 # contra el backend local
    python movil/probar_android.py --url https://consulta-medica-c51w.onrender.com/   # contra el despliegue

Requisitos: Android SDK (adb en ANDROID_HOME o en la ruta por defecto), JDK 17 o superior, el entorno del
backend (npm run setup) y un dispositivo con Android 7.0 o superior y la depuración USB activada.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

MOVIL = Path(__file__).resolve().parent
RAIZ = MOVIL.parent
BACKEND = RAIZ / "backend"


def buscar_adb() -> str:
    candidatos = []
    for var in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        if os.environ.get(var):
            candidatos.append(Path(os.environ[var]) / "platform-tools")
    candidatos.append(Path.home() / "AppData" / "Local" / "Android" / "Sdk" / "platform-tools")
    candidatos.append(Path.home() / "Android" / "Sdk" / "platform-tools")
    candidatos.append(Path.home() / "Library" / "Android" / "sdk" / "platform-tools")
    for c in candidatos:
        for nombre in ("adb.exe", "adb"):
            if (c / nombre).exists():
                return str(c / nombre)
    encontrado = shutil.which("adb")
    if encontrado:
        return encontrado
    sys.exit("No se encontró adb. Instala el Android SDK o define ANDROID_HOME.")


def adb(adb_exe: str, *args: str) -> str:
    return subprocess.run([adb_exe, *args], capture_output=True, text=True, check=True).stdout.strip()


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def python_backend() -> str:
    for p in (BACKEND / ".venv" / "Scripts" / "python.exe", BACKEND / ".venv" / "bin" / "python"):
        if p.exists():
            return str(p)
    sys.exit("Falta el entorno del backend. Ejecuta: npm install y npm run setup")


def levantar_backend(puerto: int, registro: Path) -> subprocess.Popen:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GROQ", "SUPABASE", "LANGSMITH", "LANGCHAIN"))}
    env.update({
        "CASE_STORE": "local", "SESSION_STORE": "memoria", "RAG_BACKEND": "local", "RAG_EMBEDDED": "false",
        "LANGSMITH_TRACING": "false", "PYTHONUTF8": "1",
    })
    salida = open(registro, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [python_backend(), "-m", "uvicorn", "server.main:app", "--host", "127.0.0.1", "--port", str(puerto)],
        cwd=BACKEND, env=env, stdout=salida, stderr=subprocess.STDOUT,
    )
    url = f"http://127.0.0.1:{puerto}/api/status"
    for _ in range(120):
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return proc
        except Exception:
            time.sleep(0.5)
    proc.terminate()
    sys.exit(f"El backend local no respondió en {url}; ver {registro}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", help="probar contra esta URL en lugar del backend local")
    ap.add_argument("--salida", type=Path, default=MOVIL / "resultados" / datetime.now().strftime("%Y%m%d"))
    args = ap.parse_args()

    adb_exe = buscar_adb()
    dispositivos = [l.split("\t")[0] for l in adb(adb_exe, "devices").splitlines()[1:] if l.endswith("\tdevice")]
    if not dispositivos:
        sys.exit("No hay ningún teléfono ni emulador conectado (adb devices). Activa la depuración USB y conéctalo.")
    serie = dispositivos[0]

    args.salida.mkdir(parents=True, exist_ok=True)
    inicio = datetime.now()
    proc = None
    puerto = None
    if args.url:
        base = args.url if args.url.endswith("/") else args.url + "/"
    else:
        puerto = puerto_libre()
        proc = levantar_backend(puerto, args.salida / "servidor_local.log")
        adb(adb_exe, "-s", serie, "reverse", f"tcp:{puerto}", f"tcp:{puerto}")
        base = f"http://127.0.0.1:{puerto}/"

    gradlew = MOVIL / ("gradlew.bat" if os.name == "nt" else "gradlew")
    comando = [str(gradlew), "--no-daemon", "testDebugUnitTest", "connectedDebugAndroidTest",
               f"-Pandroid.testInstrumentationRunnerArguments.baseUrl={base}"]
    env = dict(os.environ, ANDROID_SERIAL=serie)
    try:
        with open(args.salida / "consola_gradle.txt", "w", encoding="utf-8") as consola:
            r = subprocess.run(comando, cwd=MOVIL, env=env, stdout=consola, stderr=subprocess.STDOUT)
    finally:
        if proc:
            proc.terminate()
            proc.wait(timeout=20)
            try:
                adb(adb_exe, "-s", serie, "reverse", "--remove", f"tcp:{puerto}")
            except subprocess.CalledProcessError:
                pass

    # Copia los informes JUnit y HTML de Gradle.
    for origen, destino in (
        (MOVIL / "app" / "build" / "outputs" / "androidTest-results" / "connected", "instrumentadas_junit"),
        (MOVIL / "app" / "build" / "reports" / "androidTests" / "connected", "instrumentadas_html"),
        (MOVIL / "app" / "build" / "test-results" / "testDebugUnitTest", "unitarias_junit"),
        (MOVIL / "app" / "build" / "reports" / "tests" / "testDebugUnitTest", "unitarias_html"),
    ):
        if origen.exists():
            shutil.copytree(origen, args.salida / destino, dirs_exist_ok=True)

    def prop(nombre: str) -> str:
        try:
            return adb(adb_exe, "-s", serie, "shell", "getprop", nombre)
        except subprocess.CalledProcessError:
            return ""

    resumen = {"pruebas": 0, "fallas": 0, "errores": 0, "omitidas": 0}
    import xml.etree.ElementTree as ET
    for xml in (args.salida / "instrumentadas_junit").rglob("*.xml") if (args.salida / "instrumentadas_junit").exists() else []:
        raiz = ET.parse(xml).getroot()
        for suite in ([raiz] if raiz.tag == "testsuite" else raiz.iter("testsuite")):
            resumen["pruebas"] += int(suite.get("tests", 0))
            resumen["fallas"] += int(suite.get("failures", 0))
            resumen["errores"] += int(suite.get("errors", 0))
            resumen["omitidas"] += int(suite.get("skipped", 0))

    ejecucion = {
        "prueba": "Cliente Android (WebView): pruebas instrumentadas A-01 a A-08 y unitarias de UrlPolicy",
        "inicio": inicio.isoformat(timespec="seconds"),
        "fin": datetime.now().isoformat(timespec="seconds"),
        "maquina": {"sistema": platform.platform(), "python": platform.python_version(), "equipo": platform.node()},
        "dispositivo": {
            "serie": serie, "modelo": prop("ro.product.model"), "fabricante": prop("ro.product.manufacturer"),
            "android": prop("ro.build.version.release"), "api": prop("ro.build.version.sdk"),
            "emulador": prop("ro.kernel.qemu") == "1" or serie.startswith("emulator-"),
        },
        "url_probada": base if args.url else "backend local en el equipo, publicado con adb reverse en " + base,
        "comando": " ".join(comando[1:]),
        "codigo_salida_gradle": r.returncode,
        "instrumentadas": resumen,
    }
    (args.salida / "ejecucion.json").write_text(json.dumps(ejecucion, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(ejecucion, ensure_ascii=False, indent=2))
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
