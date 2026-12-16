"""Completa la evidencia de una corrida de humo con los archivos que cita el informe PDF.

Lee resultado_humo.json, navegador.json y consola_humo.txt de la carpeta indicada y escribe en ella:
  - entorno.json      perfil del servidor aislado (sin secretos)
  - ejecucion.json    fecha, ejecutor, equipo, versiones, commit y comandos exactos
  - terminal_humo.png salida de consola renderizada como imagen (texto de consola_humo.txt + consola_navegador.txt)
  - graficos/duracion_http.png   duración de cada comprobación HTTP (HM-01…HM-09)
  - graficos/comprobaciones.png  comprobaciones aprobadas por bloque (API, sesión, navegador)

Uso desde la raíz: backend/.venv/Scripts/python.exe pruebas/48_humo/evidencia_humo.py <carpeta_corrida>
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
EJECUTOR = "Rodrigo Nicolás Flores Álvarez"
PERFIL = {"CASE_STORE": "local", "SESSION_STORE": "memoria", "RAG_BACKEND": "local", "RAG_EMBEDDED": "false",
          "RAG_SERVICE_URL": "", "GROQ_API_KEYS": "", "SUPABASE_URL": "", "LANGSMITH_TRACING": "false",
          "HISTORIAL_ALUMNOS": "false", "SYNTHETIC_CASE_DATA": "false", "SYNTHETIC_EXAM_DATA": "false"}


def cmd(*args) -> str:
    try:
        return subprocess.run(args, capture_output=True, text=True, cwd=RAIZ, check=False,
                              encoding="utf-8", errors="replace").stdout.strip()
    except OSError:
        return ""


def cpu_ram():
    cpu, ram = platform.processor(), None
    if os.name == "nt":
        import ctypes
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            cpu = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()

        class E(ctypes.Structure):
            _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ulong), ("total", ctypes.c_ulonglong)] + \
                       [(f"x{i}", ctypes.c_ulonglong) for i in range(6)]
        e = E()
        e.a = ctypes.sizeof(E)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))
        ram = round(e.total / 2**30, 2)
    return cpu, ram


def version(paquete):
    try:
        from importlib.metadata import version as v
        return v(paquete)
    except Exception:
        return None


def main():
    carpeta = Path(sys.argv[1]).resolve()
    humo = json.loads((carpeta / "resultado_humo.json").read_text(encoding="utf-8"))
    nav_path = carpeta / "navegador.json"
    nav = json.loads(nav_path.read_text(encoding="utf-8")) if nav_path.exists() else None
    cpu, ram = cpu_ram()
    playwright = None
    for base in [RAIZ / "node_modules", *[Path(p) for p in os.getenv("NODE_PATH", "").split(os.pathsep) if p]]:
        if (base / "playwright" / "package.json").exists():
            playwright = json.loads((base / "playwright" / "package.json").read_text(encoding="utf-8"))["version"]
            break

    (carpeta / "entorno.json").write_text(json.dumps({
        "servidor": "uvicorn server.main:app --host 127.0.0.1 --port <puerto libre> (cwd backend)",
        "variables": PERFIL, "llamadas_externas": False,
        "nota": "Perfil aislado que fijan humo.cjs y navegador_humo.cjs; los valores vacíos anulan el .env.",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (carpeta / "ejecucion.json").write_text(json.dumps({
        "prueba": "Humo · Paciente Virtual Adaptativo",
        "fecha_api": humo["fecha"], "fecha_navegador": nav["fecha"] if nav else None,
        "registrado": datetime.now().astimezone().isoformat(timespec="seconds"),
        "ejecutor": EJECUTOR,
        "equipo": {"sistema": platform.platform(), "cpu": cpu, "nucleos_logicos": os.cpu_count(), "ram_gib": ram},
        "versiones": {"node": cmd("node", "--version"), "playwright": playwright,
                      "chromium": nav["navegador"] if nav else None, "python": platform.python_version(),
                      "uvicorn": version("uvicorn"), "fastapi": version("fastapi")},
        "repositorio": {"commit": cmd("git", "rev-parse", "HEAD"), "rama": cmd("git", "rev-parse", "--abbrev-ref", "HEAD")},
        "comandos": ["npm run test:smoke", "node pruebas/48_humo/navegador_humo.cjs <carpeta>",
                     "backend/.venv/Scripts/python.exe pruebas/48_humo/evidencia_humo.py <carpeta>"],
        "resultado": {"api_y_portada": f"{humo['aprobadas']}/{len(humo['pruebas'])}",
                      "navegador": f"{nav['aprobados']}/{len(nav['pasos'])}" if nav else None,
                      "errores_javascript": len(humo["errores_javascript"]) + (len(nav["errores_javascript"]) if nav else 0)},
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    texto = ""
    for nombre in ("consola_humo.txt", "consola_navegador.txt"):
        if (carpeta / nombre).exists():
            texto += f"PS C:\\r\\cm> # {nombre}\n" + (carpeta / nombre).read_text(encoding="utf-8") + "\n"
    lineas = texto.rstrip().splitlines()
    fig = plt.figure(figsize=(13, 0.22 * len(lineas) + 0.6), dpi=130)
    fig.patch.set_facecolor("#012456")
    fig.text(0.01, 0.99, "\n".join(l[:150] for l in lineas), va="top", ha="left", family="monospace",
             fontsize=8.5, color="#eeedf0")
    fig.savefig(carpeta / "terminal_humo.png", facecolor=fig.get_facecolor())
    plt.close(fig)

    graf = carpeta / "graficos"
    graf.mkdir(exist_ok=True)
    azul, texto_c, texto2, rejilla = "#257de0", "#191919", "#666666", "#e6e6e6"
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": texto2,
                         "xtick.color": texto2, "ytick.color": texto2})
    http = [p for p in humo["pruebas"] if p.get("http") and p["id"] not in ("HM-00", "HM-10")]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    etiquetas = [f"{p['id']}\n{p.get('ruta', '').split('?')[0][-28:]}" for p in http]
    ax.barh(range(len(http)), [p["duracion_ms"] for p in http], color=azul, height=0.6)
    for i, p in enumerate(http):
        ax.annotate(f"{p['duracion_ms']:.1f} ms", (p["duracion_ms"], i), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=8, color=texto_c)
    ax.set_yticks(range(len(http)), etiquetas, fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlabel("Duración (ms)")
    ax.grid(axis="x", color=rejilla)
    ax.set_axisbelow(True)
    ax.set_title("Duración de las comprobaciones HTTP de humo", loc="left", color=texto_c)
    fig.text(0.01, 0.01, f"Fuente: resultado_humo.json · {humo['fecha'][:10]}", fontsize=7.5, color=texto2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(graf / "duracion_http.png")
    plt.close(fig)

    bloques = {"API (HM-00…HM-06)": [p for p in humo["pruebas"] if p["id"] <= "HM-06"],
               "Sesión y turno (HM-07…HM-09)": [p for p in humo["pruebas"] if "HM-07" <= p["id"] <= "HM-09"],
               "Portada (HM-10)": [p for p in humo["pruebas"] if p["id"] == "HM-10"]}
    if nav:
        bloques["Recorrido Chromium (NV-01…NV-04)"] = nav["pasos"]
    fig, ax = plt.subplots(figsize=(8, 3.2), dpi=150)
    for i, (nombre, items) in enumerate(bloques.items()):
        ok = sum(p["resultado"] == "PASA" for p in items)
        ax.barh(i, len(items), color=rejilla, height=0.55)
        ax.barh(i, ok, color=azul, height=0.55)
        ax.annotate(f"{ok}/{len(items)} aprobadas", (len(items), i), xytext=(5, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=texto_c)
    ax.set_yticks(range(len(bloques)), list(bloques), fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(0, max(len(v) for v in bloques.values()) + 2.5)
    ax.set_xlabel("Comprobaciones")
    ax.set_title("Comprobaciones de humo aprobadas por bloque", loc="left", color=texto_c)
    fig.text(0.01, 0.01, "Fuente: resultado_humo.json y navegador.json", fontsize=7.5, color=texto2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(graf / "comprobaciones.png")
    plt.close(fig)
    print(f"Evidencia completada en {carpeta}")


if __name__ == "__main__":
    main()
