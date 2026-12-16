"""Prueba de carga con Locust · Paciente Virtual Adaptativo.

Cada usuario virtual es un estudiante invitado que hace una consulta completa, igual que en el navegador:

  1. GET  /api/caso                          → recibe un caso al azar del catálogo local (como la portada).
  2. POST /api/ai/sessions                   → abre la consulta de invitado; recibe session_id y session_token.
  3. POST /api/ai/sessions/[id]/message      → N turnos de chat (anamnesis, exploración, exámenes), con pausas
                                               de «tiempo de pensar» entre turnos. Cada turno pasa por el modelo.
  4. GET  /api/ai/sessions/[id]/events       → revisa la bitácora de la consulta (a mitad y al final).
  5. POST /api/ai/sessions/[id]/finish       → registra el diagnóstico y cierra la consulta.

Después vuelve a empezar con otro caso. Las peticiones se agrupan por plantilla de ruta ([id]) para que las
estadísticas no se partan por sesión.

Los fallos se etiquetan por causa (columna «Error» de *_failures.csv):
  - llm_no_disponible: HTTP 503 del simulador porque el proveedor (Groq) rechazó o limitó la petición.
  - rag_no_disponible, sesiones_no_disponibles: otros 503 conocidos del backend.
  - http_<código>, respuesta_invalida, red_<excepción>: el resto.

Parámetros por variables de entorno (opcionales):
  LOCUST_TURNOS_POR_CONSULTA  turnos de chat por consulta (por defecto 6)
  LOCUST_MAX_TURNOS           tope de turnos de chat en toda la corrida; 0 = sin tope (por defecto 0).
                              Al alcanzarlo, cada usuario cierra su consulta y queda en espera hasta el final.
  LOCUST_PAUSA_MIN / _MAX     tiempo de pensar entre turnos, en segundos (por defecto 3 y 6)

Uso (servidor local ya levantado en el puerto 3100):
  python -m locust -f locustfile.py --headless -u 4 -r 4 -t 90s -H http://127.0.0.1:3100 \
      --csv resultados/nivel_4u --csv-full-history --html resultados/nivel_4u.html
"""
from __future__ import annotations

import os
import random

from locust import HttpUser, between, task

TURNOS_POR_CONSULTA = int(os.getenv("LOCUST_TURNOS_POR_CONSULTA", "6"))
MAX_TURNOS = int(os.getenv("LOCUST_MAX_TURNOS", "0"))
PAUSA_MIN = float(os.getenv("LOCUST_PAUSA_MIN", "3"))
PAUSA_MAX = float(os.getenv("LOCUST_PAUSA_MAX", "6"))

# Una consulta típica de estudiante: saludo y motivo, anamnesis, exploración y exámenes. En cada paso se
# elige una de las variantes para que no todas las peticiones sean idénticas.
GUION = [
    ["Buenos días, soy el estudiante que lo va a atender. ¿Qué lo trae hoy a consulta?",
     "Hola, buenas tardes. Cuénteme, ¿cuál es el motivo de su consulta?"],
    ["¿Desde cuándo comenzó el problema y cómo ha evolucionado?",
     "¿Cuándo empezaron las molestias? ¿Han ido empeorando?"],
    ["¿Tiene alguna enfermedad previa, alergias o toma algún medicamento?",
     "¿Qué antecedentes personales y familiares tiene? ¿Fuma o bebe alcohol?"],
    ["Realizo exploración física y tomo signos vitales.",
     "Voy a examinarlo: presión arterial, frecuencia cardiaca, temperatura y exploración por aparatos."],
    ["Solicito hemograma completo y bioquímica básica.",
     "Pido un hemograma, glucosa, urea y creatinina."],
    ["Solicito una radiografía de tórax.",
     "Solicito una ecografía de la zona afectada."],
    ["¿Hay algo más que le preocupe o que no me haya contado?",
     "Con lo que me ha contado, ¿tiene alguna otra molestia?"],
    ["Le explico que vamos a revisar los resultados para llegar a un diagnóstico.",
     "Gracias. Ahora reviso los resultados de los exámenes."],
]

RUTA_MENSAJE = "/api/ai/sessions/[id]/message"
RUTA_EVENTOS = "/api/ai/sessions/[id]/events"
RUTA_CIERRE = "/api/ai/sessions/[id]/finish"

CAUSAS_503 = {
    "El simulador no puede responder en este momento": "llm_no_disponible",
    "No se pudo acceder a las sesiones": "sesiones_no_disponibles",
    "El servicio de recuperación de evidencia no está disponible": "rag_no_disponible",
}

turnos_enviados = 0  # contador global del proceso (la corrida usa un solo proceso de Locust)


def clasificar(respuesta) -> str:
    """Causa legible de una respuesta fallida, sin incluir datos de la sesión."""
    if respuesta.status_code == 0:
        return f"red_{type(respuesta.error).__name__ if respuesta.error else 'sin_respuesta'}"
    detalle = ""
    try:
        cuerpo = respuesta.json()
        detalle = cuerpo.get("detail", "") if isinstance(cuerpo, dict) else ""
    except Exception:
        pass
    if respuesta.status_code == 503:
        for texto, causa in CAUSAS_503.items():
            if isinstance(detalle, str) and texto in detalle:
                return f"{causa} (HTTP 503)"
    return f"http_{respuesta.status_code}"


class EstudianteInvitado(HttpUser):
    wait_time = between(PAUSA_MIN, PAUSA_MAX)

    def _json(self, respuesta, nombre: str, validar) -> dict | None:
        if respuesta.status_code != 200:
            respuesta.failure(clasificar(respuesta))
            return None
        try:
            datos = respuesta.json()
        except Exception:
            respuesta.failure(f"respuesta_invalida: {nombre} no devolvió JSON")
            return None
        if not validar(datos):
            respuesta.failure(f"respuesta_invalida: {nombre} sin los campos esperados")
            return None
        respuesta.success()
        return datos

    @task
    def consulta_completa(self):
        global turnos_enviados
        if MAX_TURNOS and turnos_enviados >= MAX_TURNOS:
            self.wait()
            return

        with self.client.get("/api/caso", name="/api/caso", catch_response=True) as r:
            caso = self._json(r, "caso", lambda d: bool(d.get("case_id")))
        if not caso:
            return

        with self.client.post("/api/ai/sessions", json={"case_id": caso["case_id"]},
                              name="/api/ai/sessions", catch_response=True) as r:
            sesion = self._json(r, "sesión", lambda d: bool(d.get("session_id")) and bool(d.get("session_token")))
        if not sesion:
            return
        sid = sesion["session_id"]
        cabeceras = {"X-Session-Token": sesion["session_token"]}

        for n, variantes in enumerate(GUION[:TURNOS_POR_CONSULTA], 1):
            if MAX_TURNOS and turnos_enviados >= MAX_TURNOS:
                break
            self.wait()
            turnos_enviados += 1
            with self.client.post(f"/api/ai/sessions/{sid}/message", json={"message": random.choice(variantes)},
                                  headers=cabeceras, name=RUTA_MENSAJE, catch_response=True) as r:
                self._json(r, "turno", lambda d: isinstance(d.get("response"), str) and d["response"].strip() != "")
            if n == TURNOS_POR_CONSULTA // 2:
                with self.client.get(f"/api/ai/sessions/{sid}/events", headers=cabeceras,
                                     name=RUTA_EVENTOS, catch_response=True) as r:
                    self._json(r, "eventos", lambda d: d is not None)

        with self.client.get(f"/api/ai/sessions/{sid}/events", headers=cabeceras,
                             name=RUTA_EVENTOS, catch_response=True) as r:
            self._json(r, "eventos", lambda d: d is not None)

        cierre = {
            "diagnosis": "Diagnóstico provisional a confirmar con los resultados solicitados.",
            "hypotheses": [{"name": "Hipótesis principal según la anamnesis", "discarded": False, "reason": ""}],
            "confirmado": True,
        }
        with self.client.post(f"/api/ai/sessions/{sid}/finish", json=cierre, headers=cabeceras,
                              name=RUTA_CIERRE, catch_response=True) as r:
            self._json(r, "cierre", lambda d: isinstance(d, dict))
