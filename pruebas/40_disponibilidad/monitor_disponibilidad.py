"""Prueba de disponibilidad del despliegue publicado.

Cada minuto consulta /api/status (disponibilidad de la API) y cada 15 minutos abre una consulta de invitado y envía
un turno (disponibilidad del flujo completo, con el modelo de lenguaje). Cada muestra se escribe en el CSV en cuanto
se toma, así que una interrupción no borra lo medido. Al terminar escribe el resumen.

Uso, desde la raíz del repositorio:
    backend\\.venv\\Scripts\\python.exe pruebas\\40_disponibilidad\\monitor_disponibilidad.py --horas 8
    backend\\.venv\\Scripts\\python.exe pruebas\\40_disponibilidad\\monitor_disponibilidad.py --resumir   # solo resume
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "38_ta024_metricas" / "codigo"))
from comun import detalle_error, resumen, wilson  # noqa: E402

LIMA = timezone(timedelta(hours=-5))
CARPETA = Path(__file__).resolve().parent / "resultados"
CSV_MUESTRAS = CARPETA / "muestras.csv"
CAMPOS = ["fecha", "tipo", "status", "latencia_ms", "causa_error", "detalle_error"]
PREGUNTA = "¿Desde cuándo tiene la molestia?"
CASOS = ["MED-007", "CIR-006", "EME-001", "GOB-004", "PED-009"]   # uno por especialidad, en rotación
_turnos = 0


def ahora():
    return datetime.now(LIMA)


def anotar(fila):
    nuevo = not CSV_MUESTRAS.exists()
    with CSV_MUESTRAS.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if nuevo:
            w.writeheader()
        w.writerow(fila)


def medir(cliente, tipo, funcion):
    t0 = time.perf_counter()
    try:
        r = funcion()
        status = r.status_code
        detalle, causa = detalle_error(r)
    except httpx.HTTPError as exc:
        r, status = None, (0 if isinstance(exc, httpx.TimeoutException) else -1)
        detalle, causa = detalle_error(excepcion=exc)
    fila = {"fecha": ahora().isoformat(timespec="seconds"), "tipo": tipo, "status": status,
            "latencia_ms": round((time.perf_counter() - t0) * 1000, 1), "causa_error": causa, "detalle_error": detalle}
    anotar(fila)
    return r, fila


def turno_completo(cliente):
    global _turnos
    caso = CASOS[_turnos % len(CASOS)]
    _turnos += 1
    r, fila = medir(cliente, "inicio_consulta", lambda: cliente.post("/api/ai/sessions", json={"case_id": caso}))
    if r is None or r.status_code != 200:
        return fila
    datos = r.json()
    sid = datos["session"]["session_id"] if "session" in datos else datos["session_id"]
    cab = {"X-Session-Token": datos.get("session_token", "")}
    _, fila = medir(cliente, "turno", lambda: cliente.post(f"/api/ai/sessions/{sid}/message",
                                                           json={"message": PREGUNTA}, headers=cab))
    return fila


def monitorear(base, horas, intervalo, cada_turno):
    CARPETA.mkdir(exist_ok=True)
    fin = time.monotonic() + horas * 3600
    proximo_turno = time.monotonic()
    with httpx.Client(base_url=base.rstrip("/"), timeout=60) as cliente:
        while time.monotonic() < fin:
            inicio = time.monotonic()
            _, fila = medir(cliente, "status", lambda: cliente.get("/api/status"))
            if inicio >= proximo_turno:
                fila_t = turno_completo(cliente)
                proximo_turno = inicio + cada_turno
                print(f"{fila['fecha']} status {fila['status']} · turno {fila_t['status']} {fila_t['latencia_ms']} ms "
                      f"{fila_t['causa_error']}", flush=True)
            time.sleep(max(0.0, intervalo - (time.monotonic() - inicio)))


def resumir(base):
    filas = list(csv.DictReader(CSV_MUESTRAS.open(encoding="utf-8")))
    salida = {"base_url": base, "desde": filas[0]["fecha"], "hasta": filas[-1]["fecha"], "por_tipo": {}}
    por_hora = defaultdict(lambda: [0, 0])
    for tipo in ("status", "inicio_consulta", "turno"):
        sel = [f for f in filas if f["tipo"] == tipo]
        if not sel:
            continue
        ok = [f for f in sel if f["status"] == "200"]
        bajo, alto = wilson(len(sel) - len(ok), len(sel))
        salida["por_tipo"][tipo] = {
            "muestras": len(sel), "correctas": len(ok),
            "disponibilidad_pct": round(100 * len(ok) / len(sel), 2),
            "tasa_error_ic95_pct": [round(100 * bajo, 2), round(100 * alto, 2)],
            "errores_por_causa": dict(Counter(f["causa_error"] for f in sel if f["status"] != "200")),
            "latencia_ms": {k: (round(v, 1) if isinstance(v, float) else v)
                            for k, v in resumen([float(f["latencia_ms"]) for f in ok]).items()},
        }
    for f in filas:
        if f["tipo"] == "status":
            h = f["fecha"][:13]
            por_hora[h][0] += 1
            por_hora[h][1] += f["status"] == "200"
    salida["disponibilidad_por_hora_pct"] = {h: round(100 * ok / n, 2) for h, (n, ok) in sorted(por_hora.items())}
    (CARPETA / "resumen_disponibilidad.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in salida.items() if k != "disponibilidad_por_hora_pct"}, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default="https://consulta-medica-three.vercel.app")
    ap.add_argument("--horas", type=float, default=8)
    ap.add_argument("--intervalo", type=float, default=60, help="segundos entre consultas a /api/status")
    ap.add_argument("--cada-turno", type=float, default=900, help="segundos entre turnos completos")
    ap.add_argument("--resumir", action="store_true", help="solo resume el CSV existente")
    args = ap.parse_args()
    if not args.resumir:
        monitorear(args.base_url, args.horas, args.intervalo, args.cada_turno)
    resumir(args.base_url)


if __name__ == "__main__":
    main()
