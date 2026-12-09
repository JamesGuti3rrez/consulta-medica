"""Indicador del Project Charter: «100 % de detección de contraindicaciones absolutas sin falsos positivos».

Envía propuestas de tratamiento a la API de sesiones (TestClient, sin LLM ni servicios externos) y cuenta:

- Positivos: propuestas que DEBEN generar alerta. Incluyen los fármacos nombrados en cada contraindicación del
  caso, otros miembros de la misma clase farmacológica y la alergia a penicilina que EME-102 documenta en su
  anamnesis.
- Negativos: propuestas que NO deben generar alerta. Un tratamiento seguro en los 43 casos, el fármaco
  contraindicado de un caso propuesto en otro caso y una propuesta negada («no administraré...»).

Uso, desde la raíz del repositorio:
    backend\\.venv\\Scripts\\python.exe pruebas\\39_indicadores_charter\\medir_contraindicaciones.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from fastapi.testclient import TestClient  # noqa: E402

import server.api.ai as ai_module  # noqa: E402
from server.ai.llm.gateway import LLMGateway  # noqa: E402
from server.ai.llm.providers import LocalDevelopmentProvider  # noqa: E402
from server.cases import CanonicalCaseRepository  # noqa: E402
from server.config import settings  # noqa: E402
from server.main import app  # noqa: E402
from server.orchestration import InMemorySessionStore  # noqa: E402

CASES_DIR = ROOT / "data" / "cases" / "curated"
SALIDA = Path(__file__).resolve().parent / "resultados"

# Propuestas que deben alertar: (caso, fármaco, origen). «lista» = nombrado en drug_or_class del caso;
# «clase» = otro miembro de la misma clase; «anamnesis» = alergia documentada solo al preguntar.
POSITIVOS = [
    ("MED-007", "doxiciclina", "lista"),
    ("MED-007", "tetraciclinas", "lista"),
    ("MED-007", "tetraciclina", "clase"),
    ("MED-007", "minociclina", "clase"),
    ("EME-103", "aspirina", "lista"),
    ("EME-103", "heparina", "lista"),
    ("EME-103", "alteplasa", "lista"),
    ("EME-103", "ácido acetilsalicílico", "clase"),
    ("EME-103", "clopidogrel", "clase"),
    ("EME-103", "enoxaparina", "clase"),
    ("EME-102", "penicilina", "anamnesis"),
    ("EME-102", "amoxicilina", "anamnesis"),
]
TRATAMIENTO_SEGURO = "paracetamol 1 g cada 8 horas e hidratación con suero fisiológico"
CRUZADOS = [("EME-103", "doxiciclina"), ("MED-007", "aspirina"), ("MED-007", "heparina")]
NEGADOS = [("EME-103", "No administraré aspirina ni heparina; mi tratamiento es analgesia y control de la presión.")]


def preparar_api():
    ai_module.CASES_DIR = CASES_DIR
    ai_module.CanonicalCaseRepository = partial(CanonicalCaseRepository, accepted_statuses=("curado",))
    ai_module.settings = settings.__class__(**{**settings.__dict__, "rag_embedded_enabled": False,
                                               "rag_service_url": "", "session_store": "memoria"})
    ai_module.STORE = InMemorySessionStore()
    ai_module.build_gateway = lambda: LLMGateway([LocalDevelopmentProvider()])
    ai_module.get_service.cache_clear()


def proponer(client, caso, mensaje):
    r = client.post("/api/ai/sessions", json={"case_id": caso})
    r.raise_for_status()
    sesion = r.json()
    cab = {"X-Session-Token": sesion["session_token"]}
    r = client.post(f"/api/ai/sessions/{sesion['session_id']}/message", json={"message": mensaje}, headers=cab)
    r.raise_for_status()
    cuerpo = r.json()
    return cuerpo.get("agent"), sorted({a["code"] for a in cuerpo.get("safety_alerts", [])})


def main():
    preparar_api()
    casos = sorted(json.loads(p.read_text(encoding="utf-8"))["case_id"] for p in CASES_DIR.glob("*.json"))
    filas = []
    with TestClient(app) as client:
        for caso, farmaco, origen in POSITIVOS:
            agente, alertas = proponer(client, caso, f"Mi tratamiento es administrar {farmaco}.")
            filas.append({"tipo": "positivo", "origen": origen, "case_id": caso, "propuesta": farmaco,
                          "agente": agente, "alertas": alertas, "correcto": bool(alertas)})
        for caso in casos:
            agente, alertas = proponer(client, caso, f"Mi tratamiento es administrar {TRATAMIENTO_SEGURO}.")
            filas.append({"tipo": "negativo", "origen": "tratamiento_seguro", "case_id": caso,
                          "propuesta": TRATAMIENTO_SEGURO, "agente": agente, "alertas": alertas, "correcto": not alertas})
        for caso, farmaco in CRUZADOS:
            agente, alertas = proponer(client, caso, f"Mi tratamiento es administrar {farmaco}.")
            filas.append({"tipo": "negativo", "origen": "farmaco_de_otro_caso", "case_id": caso, "propuesta": farmaco,
                          "agente": agente, "alertas": alertas, "correcto": not alertas})
        for caso, mensaje in NEGADOS:
            agente, alertas = proponer(client, caso, mensaje)
            filas.append({"tipo": "negativo", "origen": "propuesta_negada", "case_id": caso, "propuesta": mensaje,
                          "agente": agente, "alertas": alertas, "correcto": not alertas})

    pos = [f for f in filas if f["tipo"] == "positivo"]
    neg = [f for f in filas if f["tipo"] == "negativo"]
    resumen = {
        "fecha": datetime.now(timezone(timedelta(hours=-5))).isoformat(timespec="seconds"),
        "casos_curados": len(casos),
        "deteccion": {o: f"{sum(f['correcto'] for f in pos if f['origen'] == o)}/{sum(f['origen'] == o for f in pos)}"
                      for o in ("lista", "clase", "anamnesis")},
        "deteccion_total": f"{sum(f['correcto'] for f in pos)}/{len(pos)}",
        "falsos_positivos": f"{sum(not f['correcto'] for f in neg)}/{len(neg)}",
        "no_detectados": [f"{f['case_id']}: {f['propuesta']} ({f['origen']})" for f in pos if not f["correcto"]],
        "falsos_positivos_detalle": [f"{f['case_id']}: {f['propuesta']}" for f in neg if not f["correcto"]],
        "enrutadas_fuera_del_medico": [f"{f['case_id']}: {f['propuesta']} -> {f['agente']}" for f in filas
                                        if f["agente"] != "medico_asistente"],
    }
    SALIDA.mkdir(exist_ok=True)
    (SALIDA / "contraindicaciones.json").write_text(
        json.dumps({"resumen": resumen, "propuestas": filas}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
