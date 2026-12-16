"""Orquesta la prueba de carga con Locust contra un backend LOCAL y guarda toda la evidencia.

Pasos:
  1. Levanta Uvicorn (server.main:app) en un puerto libre con catálogo local, sesiones en memoria, RAG local,
     sin LangSmith ni Supabase y con las claves de Groq leídas del archivo .env indicado (solo para el proceso
     del servidor; nunca se imprimen ni se guardan).
  2. Corre Locust en modo headless una vez por nivel de usuarios (por defecto 1, 2, 4 y 8), con pausa entre
     niveles para que se recupere la cuota del proveedor. Cada nivel guarda --csv (stats, stats_history,
     failures, exceptions) y --html.
  3. Guarda consola, registro del servidor, estado de la API antes y después y ejecucion.json (fecha, equipo,
     versiones, commit, comandos exactos y configuración sin secretos).

Uso desde la raíz del repositorio:
  backend/.venv/Scripts/python.exe pruebas_validacion_final/07_carga/locust/ejecutar_locust.py \
      --env-file .env --salida pruebas_validacion_final/07_carga/resultados/locust_AAAAMMDD
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
EJECUTOR = "Rodrigo Nicolás Flores Álvarez"

# Perfil del servidor: todo local salvo el modelo (Groq). Los valores vacíos anulan lo que traiga el .env.
PERFIL = {
    "CASE_STORE": "local", "SESSION_STORE": "memoria", "RAG_BACKEND": "local",
    "RAG_EMBEDDED": "false", "RAG_SERVICE_URL": "",
    "LANGSMITH_TRACING": "false", "LANGSMITH_TRACING_V2": "false",
    "LANGCHAIN_TRACING": "false", "LANGCHAIN_TRACING_V2": "false",
    "SUPABASE_URL": "", "SUPABASE_PUBLISHABLE_KEY": "", "SUPABASE_SECRET_KEY": "",
    "HISTORIAL_ALUMNOS": "false", "SYNTHETIC_CASE_DATA": "false", "SYNTHETIC_EXAM_DATA": "false",
    "TTS_PROVIDER": "",
}
# Variables del .env que se pueden registrar (no son secretos).
REGISTRABLES = ("GROQ_MODEL", "GROQ_BASE_URL", "AI_LLM_TEMPERATURE", "AI_LLM_TIMEOUT_SECONDS",
                "AI_PROVIDER_COOLDOWN_SECONDS")


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def obtener(url: str, timeout: float = 5.0):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def ram_gib() -> float | None:
    if os.name != "nt":
        return None

    class Estado(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    e = Estado()
    e.dwLength = ctypes.sizeof(Estado)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))
    return round(e.ullTotalPhys / 2**30, 2)


def cpu_nombre() -> str:
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        except OSError:
            pass
    return platform.processor()


def salida_cmd(*cmd) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, cwd=RAIZ, check=False).stdout.strip()
    except OSError:
        return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--env-file", required=True, help="archivo .env con GROQ_API_KEYS (no se copia ni se imprime)")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--usuarios", type=int, nargs="+", default=[1, 2, 4, 8])
    ap.add_argument("--duracion", default="90s", help="duración de cada nivel (formato de Locust)")
    ap.add_argument("--topes", type=int, nargs="+", default=[20, 40, 70, 100],
                    help="tope de turnos de chat por nivel (en el mismo orden que --usuarios)")
    ap.add_argument("--pausa-niveles", type=float, default=60.0)
    ap.add_argument("--turnos-por-consulta", type=int, default=6)
    args = ap.parse_args()

    from dotenv import dotenv_values
    import locust

    salida = Path(args.salida).resolve()
    salida.mkdir(parents=True, exist_ok=True)
    valores = {k: v for k, v in dotenv_values(args.env_file).items() if v is not None}
    claves = [c for c in valores.get("GROQ_API_KEYS", "").replace(";", ",").split(",") if c.strip()]
    if not claves:
        sys.exit("El .env indicado no tiene GROQ_API_KEYS; la prueba necesita el modelo real.")

    puerto = puerto_libre()
    base = f"http://127.0.0.1:{puerto}"
    entorno_srv = {**os.environ, **valores, **PERFIL, "PORT": str(puerto), "PYTHONIOENCODING": "utf-8"}
    cmd_srv = [sys.executable, "-m", "uvicorn", "server.main:app", "--host", "127.0.0.1", "--port", str(puerto)]
    consola = open(salida / "consola_locust.txt", "w", encoding="utf-8")

    def log(texto: str):
        print(texto, flush=True)
        consola.write(texto + "\n")
        consola.flush()

    inicio = datetime.now().astimezone()
    log(f"Paciente Virtual Adaptativo · Prueba de carga con Locust · {inicio.isoformat(timespec='seconds')}")
    log(f"Servidor local {base} · perfil {json.dumps(PERFIL, ensure_ascii=False)} · claves Groq: {len(claves)}")
    srv_log = open(salida / "servidor_uvicorn.txt", "w", encoding="utf-8")
    servidor = subprocess.Popen(cmd_srv, cwd=RAIZ / "backend", env=entorno_srv, stdout=srv_log,
                                stderr=subprocess.STDOUT)
    niveles, estado_antes, estado_despues = [], None, None
    try:
        for _ in range(120):
            if servidor.poll() is not None:
                raise RuntimeError(f"Uvicorn terminó con código {servidor.returncode}; ver servidor_uvicorn.txt")
            try:
                estado_antes = {"api_status": obtener(base + "/api/status"), "ai_status": obtener(base + "/api/ai/status")}
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise RuntimeError("El servidor no respondió en 60 s")
        log(f"Servidor listo: llm_mode={estado_antes['ai_status'].get('llm_mode')} · "
            f"retrieval={estado_antes['ai_status'].get('retrieval_mode')} · "
            f"casos={estado_antes['api_status'].get('availableCases')}")
        if estado_antes["ai_status"].get("llm_mode") != "groq-pool":
            raise RuntimeError("El servidor no quedó con Groq (llm_mode distinto de groq-pool)")

        for i, (usuarios, tope) in enumerate(zip(args.usuarios, args.topes)):
            if i and args.pausa_niveles:
                log(f"Pausa de {args.pausa_niveles:.0f} s para que se recupere la cuota del proveedor...")
                time.sleep(args.pausa_niveles)
            prefijo = f"nivel_{usuarios:02d}u"
            cmd = [sys.executable, "-m", "locust", "-f", str(AQUI / "locustfile.py"), "--headless",
                   "-u", str(usuarios), "-r", str(usuarios), "-t", args.duracion,
                   "-H", base, "--csv", str(salida / prefijo), "--csv-full-history",
                   "--html", str(salida / f"{prefijo}.html"), "--only-summary",
                   "--loglevel", "INFO"]
            env_locust = {**os.environ, "LOCUST_MAX_TURNOS": str(tope),
                          "LOCUST_TURNOS_POR_CONSULTA": str(args.turnos_por_consulta), "PYTHONIOENCODING": "utf-8"}
            log(f"\n=== Nivel {usuarios} usuario(s) · {args.duracion} · tope {tope} turnos ===")
            log("$ " + " ".join(cmd).replace(str(RAIZ) + os.sep, "").replace(base, "http://127.0.0.1:<puerto>"))
            t0 = time.time()
            proc = subprocess.run(cmd, cwd=AQUI, env=env_locust, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace")
            for linea in (proc.stdout + proc.stderr).splitlines():
                log(linea)
            niveles.append({"usuarios": usuarios, "spawn_rate": usuarios, "duracion": args.duracion,
                            "tope_turnos": tope, "prefijo_csv": prefijo, "codigo_salida_locust": proc.returncode,
                            "segundos_reales": round(time.time() - t0, 1),
                            "comando": " ".join(cmd).replace(str(RAIZ) + os.sep, "").replace(base, "http://127.0.0.1:<puerto>")})
        estado_despues = {"ai_status": obtener(base + "/api/ai/status")}
    finally:
        servidor.terminate()
        try:
            servidor.wait(timeout=10)
        except subprocess.TimeoutExpired:
            servidor.kill()
        srv_log.close()
        fin = datetime.now().astimezone()
        meta = {
            "prueba": "Carga con Locust · Paciente Virtual Adaptativo",
            "fecha_inicio": inicio.isoformat(timespec="seconds"), "fecha_fin": fin.isoformat(timespec="seconds"),
            "zona_horaria": str(inicio.tzinfo), "ejecutor": EJECUTOR,
            "equipo": {"sistema": platform.platform(), "sistema_version": platform.version(), "cpu": cpu_nombre(),
                       "nucleos_logicos": os.cpu_count(), "ram_gib": ram_gib(), "maquina": platform.machine()},
            "versiones": {"python": platform.python_version(), "locust": locust.__version__,
                          "uvicorn": _version("uvicorn"), "fastapi": _version("fastapi"), "httpx": _version("httpx")},
            "repositorio": {"commit": salida_cmd("git", "rev-parse", "HEAD"),
                            "rama": salida_cmd("git", "rev-parse", "--abbrev-ref", "HEAD"),
                            "cambios_sin_commit": bool(salida_cmd("git", "status", "--porcelain", "--untracked-files=no"))},
            "comando_orquestador": " ".join([Path(sys.executable).name, *[a.replace(str(RAIZ) + os.sep, "") for a in sys.argv]]),
            "servidor": {"comando": " ".join(cmd_srv[1:]).replace(str(puerto), "<puerto>"), "cwd": "backend",
                         "base_url": "http://127.0.0.1:<puerto>", "perfil": PERFIL,
                         "llm": {k: valores.get(k) for k in REGISTRABLES if valores.get(k)},
                         "claves_groq_en_pool": len(claves)},
            "escenario": {"usuario": "EstudianteInvitado (locustfile.py)", "turnos_por_consulta": args.turnos_por_consulta,
                          "pausa_entre_turnos_s": [3, 6], "pausa_entre_niveles_s": args.pausa_niveles},
            "niveles": niveles, "estado_antes": estado_antes, "estado_despues": estado_despues,
        }
        (salida / "ejecucion.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        log(f"\nEvidencia en {salida.relative_to(RAIZ) if salida.is_relative_to(RAIZ) else salida}")
        consola.close()


def _version(paquete: str) -> str | None:
    try:
        from importlib.metadata import version
        return version(paquete)
    except Exception:
        return None


if __name__ == "__main__":
    main()
