"""Inventario de endpoints de la API y pruebas de integración que los ejercitan.

1. Importa la aplicación FastAPI real (backend/server/main.py) y enumera todas sus rutas: método, ruta, módulo,
   autenticación o rol exigido (según las dependencias de FastAPI) y modelo de entrada.
2. Corre las suites de backend/tests con este archivo cargado como complemento de pytest (-p listar_endpoints):
   cada petición que llega a una ruta queda registrada con la prueba que la hizo y el código HTTP devuelto.
   Las pruebas no usan red ni modelo de lenguaje (backend/tests/conftest.py vacía las claves).
3. Escribe ../resultados/endpoints.csv y ../resultados/endpoints.md (y endpoints_traza.json con el detalle).

Batería de integración = backend/tests/integration y backend/tests/groups (igual que correr_por_tipo.py).
Las demás suites (unitarias, security, sprint2, rag) se informan aparte, en «Otras suites».

Uso, desde la raíz del repositorio:
    backend/.venv/Scripts/python.exe pruebas_validacion_final/05_integracion/codigo/listar_endpoints.py [--sin-correr]

--sin-correr reutiliza endpoints_traza.json en lugar de volver a correr pytest. La suite de grupos necesita
node_modules (npm install) para su PostgreSQL de prueba.
"""
from __future__ import annotations

import argparse
import csv
import inspect
import json
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

CODIGO = Path(__file__).resolve().parent
CARPETA = CODIGO.parent
RESULTADOS = CARPETA / "resultados"
RAIZ = CARPETA.parents[1]
BACKEND = RAIZ / "backend"
TRAZA = RESULTADOS / "endpoints_traza.json"
INTEGRACION = ("tests/integration/", "tests/groups/")

ENTORNO_SEGURO = {
    "LANGSMITH_TRACING": "false", "LANGSMITH_TRACING_V2": "false", "LANGCHAIN_TRACING": "false",
    "LANGCHAIN_TRACING_V2": "false", "LANGSMITH_API_KEY": "", "GROQ_API_KEYS": "", "GROQ_API_KEY": "",
    "RAGAS_DO_NOT_TRACK": "true", "PYTHONIOENCODING": "utf-8",
}

# Descripción breve de cada operación (método, ruta). Se revisa al agregar rutas: las nuevas salen «(sin descripción)».
DESCRIPCION = {
    ("GET", "/api/ai/status"): "Estado del SMA: proveedor LLM, RAG y almacenes configurados",
    ("POST", "/api/ai/sessions"): "Inicia una consulta con un caso (alumno o invitado con credencial de capacidad)",
    ("GET", "/api/ai/sessions"): "Lista las consultas abiertas del alumno para reanudarlas (HU-009)",
    ("GET", "/api/ai/sessions/{session_id}"): "Estado público de una consulta",
    ("GET", "/api/ai/sessions/{session_id}/restore"): "Reanuda una consulta abierta: turnos, evidencias e hipótesis",
    ("PATCH", "/api/ai/sessions/{session_id}/progress"): "Guarda las hipótesis de trabajo del alumno",
    ("POST", "/api/ai/sessions/{session_id}/message"): "Envía un turno; el orquestador lo deriva a un agente",
    ("GET", "/api/ai/sessions/{session_id}/events"): "Eventos de la consulta (inicio, turnos, cierre)",
    ("POST", "/api/ai/sessions/{session_id}/finish"): "Registra el diagnóstico final, evalúa y cierra (HU-006)",
    ("GET", "/api/ai/sessions/{session_id}/report"): "Reporte final de una consulta cerrada (HU-007)",
    ("GET", "/api/v1/rag/health"): "Salud del servicio RAG",
    ("POST", "/api/v1/rag/reload"): "Recarga el índice del RAG",
    ("POST", "/api/v1/rag/evidence/search"): "Busca evidencia del caso dentro de los IDs autorizados",
    ("POST", "/api/v1/rag/cases/search"): "Busca casos similares",
    ("POST", "/api/v1/rag/knowledge/search"): "Busca en la base de conocimiento médico",
    ("GET", "/api/docente/sesion"): "Usuario y rol de la sesión del panel docente",
    ("GET", "/api/docente/casos"): "Catálogo de casos para el docente",
    ("GET", "/api/docente/casos/{case_id}"): "Detalle completo de un caso (incluye referencia)",
    ("POST", "/api/docente/consistencia"): "Revisa la consistencia clínica de un caso propuesto",
    ("GET", "/api/docente/plantilla"): "Descarga la plantilla de importación (JSON o XLSX)",
    ("POST", "/api/docente/importaciones/validar"): "Valida un archivo de casos antes de publicarlo",
    ("POST", "/api/docente/importaciones"): "Publica los casos validados",
    ("POST", "/api/docente/rag/sincronizar"): "Sincroniza todos los casos con el índice RAG",
    ("POST", "/api/docente/casos/{case_id}/probar-rag"): "Prueba una búsqueda RAG sobre un caso",
    ("GET", "/api/voz/estado"): "Indica si la voz neuronal está activa",
    ("GET", "/api/voz"): "Sintetiza voz (audio/mpeg) para un personaje",
    ("GET", "/api/grupos/doctor"): "Grupos del docente",
    ("POST", "/api/grupos/doctor"): "Crea un grupo (HU-014)",
    ("GET", "/api/grupos/doctor/{group_id}"): "Detalle de un grupo: miembros, actividades y resultados",
    ("PATCH", "/api/grupos/doctor/{group_id}"): "Edita nombre o descripción del grupo",
    ("POST", "/api/grupos/doctor/{group_id}/miembros"): "Inscribe a un alumno registrado",
    ("DELETE", "/api/grupos/doctor/{group_id}/miembros/{student_id}"): "Retira a un alumno del grupo",
    ("POST", "/api/grupos/doctor/{group_id}/actividades"): "Asigna un caso como actividad del grupo",
    ("PATCH", "/api/grupos/doctor/actividades/{assignment_id}"): "Cierra o reabre una actividad",
    ("GET", "/api/grupos/mios"): "Grupos y actividades del alumno",
    ("GET", "/api/grupos/actividades/{assignment_id}"): "Detalle de una actividad para el alumno",
    ("POST", "/api/grupos/actividades/{assignment_id}/iniciar"): "Inicia (o retoma) la consulta de una actividad",
    ("GET", "/api/caso"): "Caso curado al azar (filtrable por especialidad)",
    ("GET", "/api/status"): "Estado general del servidor",
    ("GET", "/api/config"): "Configuración pública del navegador (clave pública de Supabase)",
    ("*", "/api/{rest:path}"): "Ruta comodín: responde 404 a cualquier otra ruta /api/",
}

# Dependencia de FastAPI → requisito de acceso. Se toma la más restrictiva presente.
AUTENTICACION = [
    ("require_internal_token", "Token de servicio (X-RAG-Token); sin RAG_HTTP_TOKEN responde 404"),
    ("require_staff", "Profesor o administrativo (Bearer de Supabase + rol)"),
    ("authorize_session", "Dueño de la sesión: Bearer del alumno o X-Session-Token del invitado"),
    ("authorize_authenticated_student", "Alumno autenticado (Bearer)"),
    ("current_user", "Usuario autenticado (Bearer)"),
]
SIN_DEPENDENCIA = {
    ("POST", "/api/ai/sessions"): "Pública; Bearer opcional (si viene, la sesión queda a nombre del alumno)",
}


# ---------------------------------------------------------------------------------------------------------------
# Complemento de pytest (solo con -p listar_endpoints y ENDPOINTS_TRAZA definida).
# ---------------------------------------------------------------------------------------------------------------
_REGISTROS: list[dict] = []


def pytest_configure(config):
    if not os.environ.get("ENDPOINTS_TRAZA"):
        return
    from fastapi import routing

    original = routing.APIRoute.handle

    async def handle(self, scope, receive, send):
        actual = os.environ.get("PYTEST_CURRENT_TEST", "")
        fila = {"prueba": actual.rsplit(" (", 1)[0] if actual else "(fuera de prueba)",
                "metodo": scope.get("method"), "ruta": self.path, "estado": None}

        async def enviar(mensaje):
            if mensaje.get("type") == "http.response.start":
                fila["estado"] = mensaje.get("status")
            await send(mensaje)

        try:
            return await original(self, scope, receive, enviar)
        finally:
            _REGISTROS.append(fila)

    routing.APIRoute.handle = handle


def pytest_unconfigure(config):
    destino = os.environ.get("ENDPOINTS_TRAZA")
    if destino:
        Path(destino).write_text(json.dumps(_REGISTROS, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------------
# Inventario de rutas.
# ---------------------------------------------------------------------------------------------------------------
def _rutas_api(app):
    from fastapi.routing import APIRoute

    def recorrer(rutas):
        for ruta in rutas:
            if isinstance(ruta, APIRoute):
                yield ruta
            elif hasattr(ruta, "original_router"):  # FastAPI ≥ 0.140 incluye los routers de forma diferida
                yield from recorrer(ruta.original_router.routes)
            elif hasattr(ruta, "routes") and not hasattr(ruta, "app"):
                yield from recorrer(ruta.routes)

    return list(recorrer(app.routes))


def _dependencias(dependant, acumuladas=None) -> list[str]:
    acumuladas = [] if acumuladas is None else acumuladas
    for dep in dependant.dependencies:
        if dep.call is not None:
            acumuladas.append(getattr(dep.call, "__name__", repr(dep.call)))
        _dependencias(dep, acumuladas)
    return acumuladas


def _entrada(ruta) -> str:
    from pydantic import BaseModel

    partes = []
    for nombre, parametro in inspect.signature(ruta.endpoint).parameters.items():
        tipo = parametro.annotation
        candidatos = getattr(tipo, "__args__", None) or (tipo,)
        modelos = [c.__name__ for c in candidatos if inspect.isclass(c) and issubclass(c, BaseModel)]
        if modelos:
            partes.append(f"cuerpo {modelos[0]}")
    consulta = [p.name for p in ruta.dependant.query_params]
    if consulta:
        partes.append("consulta: " + ", ".join(consulta))
    return "; ".join(partes) or "—"


def inventario() -> list[dict]:
    os.environ.update(ENTORNO_SEGURO)
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    from server.main import app

    filas = []
    for ruta in _rutas_api(app):
        metodos = sorted(ruta.methods - {"HEAD", "OPTIONS"})
        comodin = len(metodos) > 1
        dependencias = _dependencias(ruta.dependant)
        for metodo in (["*"] if comodin else metodos):
            acceso = next((texto for nombre, texto in AUTENTICACION if nombre in dependencias),
                          SIN_DEPENDENCIA.get((metodo, ruta.path), "Pública"))
            filas.append({
                "metodo": "/".join(metodos) if comodin else metodo, "clave_metodo": metodo, "ruta": ruta.path,
                "modulo": ruta.endpoint.__module__, "funcion": ruta.endpoint.__name__,
                "descripcion": DESCRIPCION.get((metodo, ruta.path)) or (inspect.getdoc(ruta.endpoint) or "").split("\n")[0]
                or "(sin descripción)",
                "autenticacion": acceso, "entrada": _entrada(ruta), "en_openapi": ruta.include_in_schema,
            })
    return filas


# ---------------------------------------------------------------------------------------------------------------
# Traza y salida.
# ---------------------------------------------------------------------------------------------------------------
def correr_traza() -> None:
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    entorno = {**os.environ, **ENTORNO_SEGURO, "ENDPOINTS_TRAZA": str(TRAZA),
               "PYTHONPATH": os.pathsep.join([str(CODIGO), str(BACKEND)])}
    comando = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "listar_endpoints", "tests"]
    print("Corriendo backend/tests con el registro de endpoints…", flush=True)
    proceso = subprocess.run(comando, cwd=BACKEND, env=entorno)
    if proceso.returncode not in (0, 1):
        raise SystemExit(f"pytest terminó con código {proceso.returncode}")


def _corto(prueba: str) -> str:
    archivo, _, nombre = prueba.partition("::")
    return f"{archivo.rsplit('/', 1)[-1].removesuffix('.py')}::{nombre.split('[')[0]}"


def escribir(filas: list[dict]) -> None:
    registros = json.loads(TRAZA.read_text(encoding="utf-8")) if TRAZA.exists() else []
    integracion: dict[tuple, set] = defaultdict(set)
    otras: dict[tuple, set] = defaultdict(set)
    codigos: dict[tuple, set] = defaultdict(set)
    for r in registros:
        metodos_comodin = {f["ruta"] for f in filas if f["clave_metodo"] == "*"}
        clave = ("*" if r["ruta"] in metodos_comodin else r["metodo"], r["ruta"])
        destino = integracion if r["prueba"].startswith(INTEGRACION) else otras
        destino[clave].add(_corto(r["prueba"]))
        if r["estado"] is not None and r["prueba"].startswith(INTEGRACION):
            codigos[clave].add(r["estado"])

    salida = []
    for f in filas:
        clave = (f["clave_metodo"], f["ruta"])
        pruebas_int = sorted(integracion.get(clave, ()))
        pruebas_otras = sorted(otras.get(clave, ()))
        salida.append({
            "Método": f["metodo"], "Ruta": f["ruta"], "Descripción breve": f["descripcion"],
            "Autenticación/rol": f["autenticacion"], "Entrada": f["entrada"],
            "Módulo": f"{f['modulo']}.{f['funcion']}",
            "Prueba(s) de integración que lo cubren": "; ".join(pruebas_int),
            "N.º pruebas de integración": len(pruebas_int),
            "Códigos HTTP observados": ", ".join(str(c) for c in sorted(codigos.get(clave, ()))),
            "Otras suites": "; ".join(pruebas_otras),
            "Estado": "cubierto" if pruebas_int else "no cubierto",
        })
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    with (RESULTADOS / "endpoints.csv").open("w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(salida[0]))
        escritor.writeheader()
        escritor.writerows(salida)

    def lista(texto: str, n: int = 3) -> str:
        pruebas = [p for p in texto.split("; ") if p]
        if not pruebas:
            return "—"
        resto = f" y {len(pruebas) - n} más" if len(pruebas) > n else ""
        return ", ".join(f"`{p}`" for p in pruebas[:n]) + resto

    total = len(salida)
    cubiertos = sum(s["Estado"] == "cubierto" for s in salida)
    md = [f"Endpoints cubiertos por la batería de integración: **{cubiertos} de {total}**.", "",
          "| Método | Ruta | Descripción breve | Autenticación/rol | Prueba(s) de integración que lo cubren "
          "| Códigos HTTP | Estado |",
          "|:--|:--|:--|:--|:--|:--|:--|"]
    for s in salida:
        estado = "cubierto" if s["Estado"] == "cubierto" else "**no cubierto**"
        md.append(f"| {s['Método']} | `{s['Ruta']}` | {s['Descripción breve']} | {s['Autenticación/rol']} | "
                  f"{lista(s['Prueba(s) de integración que lo cubren'])} | {s['Códigos HTTP observados'] or '—'} | "
                  f"{estado} |")
    sin = [s for s in salida if s["Estado"] != "cubierto"]
    if sin:
        md += ["", "Endpoints sin prueba de integración y dónde se prueban en otras suites:", ""]
        for s in sin:
            md.append(f"- {s['Método']} `{s['Ruta']}`: {lista(s['Otras suites'])}")
    (RESULTADOS / "endpoints.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Endpoints cubiertos por integración: {cubiertos} de {total}")


def main() -> int:
    argumentos = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    argumentos.add_argument("--sin-correr", action="store_true", help="reutilizar endpoints_traza.json")
    opciones = argumentos.parse_args()
    filas = inventario()
    if not opciones.sin_correr or not TRAZA.exists():
        correr_traza()
    escribir(filas)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
