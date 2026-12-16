"""Grafo de estados de la consulta para la prueba de caja blanca.

Lee las transiciones directamente del código del backend:
- server/engine/state_machine/service.py (ClinicalStateMachine.advance): fase clínica según la intención del turno;
- server/orchestration/service.py (MultiAgentSessionService): inicio de la sesión y cierre con /finish.

Para cada combinación fase × intención llama a la función real y registra con sys.settrace las líneas que
recorre; así cada transición queda asociada a la línea (y al arco de rama) que la produce.

Salidas en ../resultados/:
- grafo_estados.png: diagrama de máquina de estados (UML) de la fase de la sesión, 200 ppp;
- grafo_orquestador.png: grafo LangGraph de un turno (topología estrella), leído con get_graph();
- grafo_estados_transiciones.csv y .md: transiciones, guardas, líneas, cobertura y pruebas que las disparan;
- grafo_estados_traza.json (solo con --trazar): qué prueba disparó cada transición.

Uso, desde la raíz del repositorio:
    backend/.venv/Scripts/python.exe pruebas_validacion_final/04_caja_blanca/codigo/grafo_estados.py [--trazar]

--trazar corre backend/tests con este archivo cargado como complemento de pytest (-p grafo_estados). Las pruebas
no usan red ni modelo de lenguaje: backend/tests/conftest.py vacía las claves y usa almacenes locales. Sin la
opción se reutiliza la traza guardada.
"""
from __future__ import annotations

import argparse
import ast
import csv
import inspect
import json
import os
import subprocess
import sys
import textwrap
from collections import defaultdict
from pathlib import Path

CODIGO = Path(__file__).resolve().parent
CARPETA = CODIGO.parent
RESULTADOS = CARPETA / "resultados"
RAIZ = CARPETA.parents[1]
BACKEND = RAIZ / "backend"
TRAZA = RESULTADOS / "grafo_estados_traza.json"
COBERTURA = RESULTADOS / "cobertura.json"

ENTORNO_SEGURO = {
    "LANGSMITH_TRACING": "false", "LANGSMITH_TRACING_V2": "false", "LANGCHAIN_TRACING": "false",
    "LANGCHAIN_TRACING_V2": "false", "LANGSMITH_API_KEY": "", "GROQ_API_KEYS": "", "GROQ_API_KEY": "",
    "RAGAS_DO_NOT_TRACK": "true", "PYTHONIOENCODING": "utf-8",
}

ARCHIVO_FSM = "server/engine/state_machine/service.py"
ARCHIVO_SERVICIO = "server/orchestration/service.py"


# ---------------------------------------------------------------------------------------------------------------
# Complemento de pytest (solo cuando pytest carga este archivo con -p grafo_estados y GRAFO_TRAZA está definida).
# ---------------------------------------------------------------------------------------------------------------
_REGISTROS: list[dict] = []


def _prueba_actual() -> str:
    actual = os.environ.get("PYTEST_CURRENT_TEST", "")
    return actual.rsplit(" (", 1)[0] if actual else "(fuera de prueba)"


def pytest_collection_finish(session):  # noqa: D401 - gancho de pytest
    """Se instala después de la recolección: conftest.py ya fijó el entorno de pruebas."""
    if not os.environ.get("GRAFO_TRAZA"):
        return
    from server.domain import Intent, SessionPhase
    from server.engine.state_machine.service import ClinicalStateMachine
    from server.orchestration.service import MultiAgentSessionService

    advance = ClinicalStateMachine.advance

    def advance_registrado(self, current, intent):
        fila = {"prueba": _prueba_actual(), "tipo": "advance",
                "origen": getattr(current, "value", repr(current)), "intencion": getattr(intent, "value", repr(intent))}
        try:
            resultado = advance(self, current, intent)
        except ValueError:
            _REGISTROS.append({**fila, "tipo": "entrada_invalida"})
            raise
        _REGISTROS.append({**fila, "destino": resultado.value})
        return resultado

    prepare_start = MultiAgentSessionService.prepare_start

    def prepare_start_registrado(self, *args, **kwargs):
        estado = prepare_start(self, *args, **kwargs)
        _REGISTROS.append({"prueba": _prueba_actual(), "tipo": "inicio", "origen": "inicial",
                           "destino": estado.get("phase")})
        return estado

    finish = MultiAgentSessionService.finish

    def finish_registrado(self, session_id, *args, **kwargs):
        # Se lee la fase previa de la misma lectura que hace finish(), sin pedir al almacén una lectura extra.
        visto: dict = {}
        store = self.store
        propio = "get" in vars(store) if hasattr(store, "__dict__") else False
        original = store.get

        def get(sid, *a, **k):
            estado = original(sid, *a, **k)
            if "fase" not in visto and isinstance(estado, dict):
                visto["fase"] = estado.get("phase")
            return estado

        try:
            store.get = get
            instalado = True
        except (AttributeError, TypeError):
            instalado = False
        try:
            resultado = finish(self, session_id, *args, **kwargs)
        finally:
            if instalado:
                if propio:
                    store.get = original
                else:
                    del store.get
        _REGISTROS.append({"prueba": _prueba_actual(), "tipo": "finish", "origen": visto.get("fase"),
                           "destino": resultado.get("phase") if isinstance(resultado, dict) else None})
        return resultado

    message = MultiAgentSessionService.message

    def message_registrado(self, session_id, *args, **kwargs):
        try:
            return message(self, session_id, *args, **kwargs)
        except ValueError as exc:
            if "finaliz" in str(exc):
                _REGISTROS.append({"prueba": _prueba_actual(), "tipo": "mensaje_rechazado",
                                   "origen": SessionPhase.FINALIZADA.value})
            raise

    ClinicalStateMachine.advance = advance_registrado
    MultiAgentSessionService.prepare_start = prepare_start_registrado
    MultiAgentSessionService.finish = finish_registrado
    MultiAgentSessionService.message = message_registrado
    _ = Intent  # importado para validar el entorno


def pytest_unconfigure(config):
    destino = os.environ.get("GRAFO_TRAZA")
    if destino:
        Path(destino).write_text(json.dumps(_REGISTROS, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------------
# Lectura de la máquina de estados desde el código.
# ---------------------------------------------------------------------------------------------------------------
def _importar_backend():
    os.environ.update(ENTORNO_SEGURO)
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    from server.domain import Intent, SessionPhase
    from server.engine.state_machine import service as fsm
    from server.orchestration import service as servicio
    return Intent, SessionPhase, fsm, servicio


def _lineas_recorridas(funcion, *args):
    codigo = funcion.__code__
    lineas: list[int] = []

    def rastreo(frame, evento, _arg):
        if frame.f_code is not codigo:
            return None
        if evento == "line":
            lineas.append(frame.f_lineno)
        return rastreo

    sys.settrace(rastreo)
    try:
        resultado = funcion(*args)
    finally:
        sys.settrace(None)
    return resultado, lineas


def _guardas(funcion) -> dict[int, tuple[int, str]]:
    """Línea del return → (línea del if, condición) para cada if de advance()."""
    fuente, inicio = inspect.getsourcelines(funcion)
    arbol = ast.parse(textwrap.dedent("".join(fuente)))
    guardas = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.If) and nodo.body and isinstance(nodo.body[0], ast.Return):
            guardas[nodo.body[0].lineno + inicio - 1] = (nodo.lineno + inicio - 1, ast.unparse(nodo.test))
    return guardas


def _linea(funcion, texto: str, sentencia: bool = False) -> int:
    """Línea donde aparece el texto; con sentencia=True, primera línea de la sentencia que la contiene
    (la que registra coverage.py cuando la sentencia ocupa varias líneas)."""
    fuente, inicio = inspect.getsourcelines(funcion)
    for i, linea in enumerate(fuente):
        if texto in linea:
            encontrada = inicio + i
            break
    else:
        raise LookupError(f"No se encontró «{texto}» en {funcion.__qualname__}")
    if not sentencia:
        return encontrada
    arbol = ast.parse(textwrap.dedent("".join(fuente)))
    candidatas = [n for n in ast.walk(arbol) if isinstance(n, ast.stmt) and not isinstance(n, ast.FunctionDef)
                  and n.lineno + inicio - 1 <= encontrada <= n.end_lineno + inicio - 1]
    mas_interna = min(candidatas, key=lambda n: n.end_lineno - n.lineno)
    return mas_interna.lineno + inicio - 1


ABREV = {"anamnesis": "anam", "examenes": "exam", "hipotesis": "hip", "diagnostico": "dx", "cierre": "fin"}


def leer_maquina():
    Intent, SessionPhase, fsm, servicio = _importar_backend()
    maquina = fsm.ClinicalStateMachine()
    orden = sorted(SessionPhase, key=lambda fase: fsm._PHASE_ORDER[fase])
    destino_por_intencion = {i.value: f.value for i, f in fsm._TARGET_BY_INTENT.items()}
    guardas = _guardas(fsm.ClinicalStateMachine.advance)
    linea_inicio_def = fsm.ClinicalStateMachine.advance.__code__.co_firstlineno

    grupos: dict[tuple, list[str]] = defaultdict(list)
    for origen in orden:
        for intencion in Intent:
            destino, lineas = _lineas_recorridas(maquina.advance, origen, intencion)
            retorno = lineas[-1]
            grupos[(origen.value, destino.value, retorno)].append(intencion.value)

    transiciones = []
    S = SessionPhase
    # Inicio: prepare_start() crea la sesión en PRESENTACION.
    linea_ini = _linea(servicio.MultiAgentSessionService.prepare_start, '"phase": SessionPhase.PRESENTACION',
                      sentencia=True)
    transiciones.append({"origen": "inicial", "destino": S.PRESENTACION.value, "evento": "POST /api/ai/sessions | POST /api/grupos/actividades/{id}/iniciar",
                         "guarda": "", "archivo": ARCHIVO_SERVICIO, "lineas": str(linea_ini), "arco": "",
                         "linea_destino": linea_ini, "clave": ("inicio", "inicial"), "intenciones": []})
    for (origen, destino, retorno), intenciones in grupos.items():
        if retorno in guardas:
            linea_if, condicion = guardas[retorno]
            guarda = f"[{condicion.replace('SessionPhase.', '')}]"
            arco = f"{linea_if}→{retorno}"
        else:
            guarda = "[orden(destino) > orden(actual)]" if origen != destino else "[orden(destino) ≤ orden(actual)]"
            arco = f"{retorno}"
        transiciones.append({
            "origen": origen, "destino": destino, "evento": " | ".join(intenciones), "guarda": guarda,
            "archivo": ARCHIVO_FSM, "lineas": arco, "arco": arco if "→" in arco else "", "linea_destino": retorno,
            "clave": ("advance", origen, tuple(intenciones)), "intenciones": intenciones,
        })
    # Cierre: finish() pasa cualquier fase abierta a FINALIZADA; repetido sobre FINALIZADA es idempotente.
    fin = servicio.MultiAgentSessionService.finish
    linea_idem_if = _linea(fin, "SessionPhase.FINALIZADA.value and session.get(\"evaluation\")")
    linea_idem = linea_idem_if + 1
    linea_fin = _linea(fin, 'session["phase"] = SessionPhase.FINALIZADA.value')
    for origen in orden:
        if origen == S.FINALIZADA:
            transiciones.append({"origen": origen.value, "destino": origen.value,
                                 "evento": "POST /finish (repetido)", "guarda": "[ya evaluada]",
                                 "archivo": ARCHIVO_SERVICIO, "lineas": f"{linea_idem_if}→{linea_idem}",
                                 "arco": f"{linea_idem_if}→{linea_idem}", "linea_destino": linea_idem,
                                 "clave": ("finish", origen.value), "intenciones": []})
        else:
            transiciones.append({"origen": origen.value, "destino": S.FINALIZADA.value,
                                 "evento": "POST /finish", "guarda": "/ evaluar consulta",
                                 "archivo": ARCHIVO_SERVICIO, "lineas": str(linea_fin), "arco": "",
                                 "linea_destino": linea_fin, "clave": ("finish", origen.value), "intenciones": []})
    posicion = {f.value: i for i, f in enumerate(orden)}
    posicion["inicial"] = -1
    tipo = {"inicio": 0, "advance": 1, "finish": 2}
    transiciones.sort(key=lambda t: (tipo[t["clave"][0]], posicion[t["origen"]], posicion[t["destino"]]))
    for numero, t in enumerate(transiciones):
        t["id"] = f"T{numero:02d}"
    extra = {
        "linea_invalida": f"{linea_inicio_def + 1}–{linea_inicio_def + 4}",
        "linea_rechazo": _linea(servicio.MultiAgentSessionService.message, "SessionPhase.FINALIZADA.value"),
    }
    return [f.value for f in orden], destino_por_intencion, transiciones, extra


# ---------------------------------------------------------------------------------------------------------------
# Traza y cobertura.
# ---------------------------------------------------------------------------------------------------------------
def correr_traza() -> None:
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    entorno = {**os.environ, **ENTORNO_SEGURO, "GRAFO_TRAZA": str(TRAZA),
               "PYTHONPATH": os.pathsep.join([str(CODIGO), str(BACKEND)])}
    comando = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "grafo_estados", "tests"]
    print("Corriendo backend/tests con la traza de transiciones…", flush=True)
    proceso = subprocess.run(comando, cwd=BACKEND, env=entorno)
    if proceso.returncode not in (0, 1):
        raise SystemExit(f"pytest terminó con código {proceso.returncode}")


def pruebas_por_transicion(transiciones) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    cubiertas: dict[str, set[str]] = defaultdict(set)
    notas: dict[str, set[str]] = defaultdict(set)
    if not TRAZA.exists():
        return {}, {}
    indice = {}
    for t in transiciones:
        clave = t["clave"]
        if clave[0] == "advance":
            for intencion in clave[2]:
                indice[("advance", clave[1], intencion)] = t["id"]
        else:
            indice[clave] = t["id"]
    for r in json.loads(TRAZA.read_text(encoding="utf-8")):
        prueba = r["prueba"].replace("tests/", "", 1)
        if r["tipo"] == "advance":
            tid = indice.get(("advance", r["origen"], r["intencion"]))
        elif r["tipo"] == "inicio":
            tid = indice.get(("inicio", "inicial"))
        elif r["tipo"] == "finish":
            tid = indice.get(("finish", r["origen"]))
        else:
            notas[r["tipo"]].add(prueba)
            continue
        if tid:
            cubiertas[tid].add(prueba)
    return ({k: sorted(v) for k, v in cubiertas.items()}, {k: sorted(v) for k, v in notas.items()})


def lineas_ejecutadas() -> dict[str, set[int]]:
    if not COBERTURA.exists():
        return {}
    datos = json.loads(COBERTURA.read_text(encoding="utf-8"))
    return {ruta.replace("\\", "/"): set(info.get("executed_lines", [])) for ruta, info in datos["files"].items()}


# ---------------------------------------------------------------------------------------------------------------
# Dibujo.
# ---------------------------------------------------------------------------------------------------------------
NOMBRE = {"presentacion": "PRESENTACION", "anamnesis": "ANAMNESIS", "examenes": "EXAMENES",
          "hipotesis": "HIPOTESIS", "diagnostico": "DIAGNOSTICO", "cierre": "CIERRE", "finalizada": "FINALIZADA"}
VERDE, ROJO, GRIS, TINTA = "#1b7f4b", "#c0392b", "#6b7280", "#1f2937"


def dibujar_estados(fases, destino_por_intencion, transiciones, cubiertas, salida: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle

    from matplotlib.path import Path as Trazo

    clinicas = fases[:5]
    ancho, alto, paso = 2.0, 0.85, 3.1
    pos = {f: (1.9 + i * paso, 6.0) for i, f in enumerate(clinicas)}
    pos["cierre"] = (pos["hipotesis"][0] - paso / 2, 2.2)
    pos["finalizada"] = (11.0, -0.75)

    fig, ax = plt.subplots(figsize=(17, 12.5))
    ax.set_xlim(-0.6, 16.2)
    ax.set_ylim(-4.6, 10.9)
    ax.axis("off")

    def caja(x0, y0, x1, y1, titulo, color, estilo="-", z=0):
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.35",
                                    fill=False, ec=color, lw=1.3, ls=estilo, zorder=z))
        ax.text(x0 + 0.25, y1 - 0.12, titulo, ha="left", va="top", fontsize=10.5, color=color, style="italic",
                zorder=z)

    caja(-0.2, 0.9, 15.9, 10.6, "Consulta abierta (fase ≠ FINALIZADA)", GRIS)
    caja(0.35, 3.75, 15.5, 9.95, "Fase clínica en curso: advance() solo avanza según _PHASE_ORDER", GRIS, "--")

    def estado(fase):
        x, y = pos[fase]
        ax.add_patch(FancyBboxPatch((x - ancho / 2, y - alto / 2), ancho, alto,
                                    boxstyle="round,pad=0,rounding_size=0.25", fc="#eef2ff", ec=TINTA, lw=1.6,
                                    zorder=3))
        ax.text(x, y, NOMBRE[fase], ha="center", va="center", fontsize=11, weight="bold", color=TINTA, zorder=4)

    for fase in fases:
        estado(fase)

    por_par = defaultdict(list)
    for t in transiciones:
        por_par[(t["origen"], t["destino"], t["clave"][0])].append(t)

    def color(ids):
        todas = all(i in cubiertas for i in ids)
        return (VERDE, "-") if todas else (ROJO, "--")

    def etiqueta(x, y, texto, col, **kw):
        kw.setdefault("fontsize", 9)
        ax.text(x, y, texto, ha="center", va="center", color=col, zorder=6,
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92), **kw)

    def flecha(p0, p1, col, ls, rad=0.0, z=2):
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=15, color=col, lw=1.4, ls=ls,
                                     connectionstyle=f"arc3,rad={rad}", zorder=z, shrinkA=0, shrinkB=0))

    def lazo(x, y, col, ls, hacia="abajo", tam=0.75):
        """Autotransición: curva que sale y vuelve al mismo borde del estado."""
        if hacia == "abajo":
            puntos = [(x - 0.28, y), (x - 0.75, y - tam), (x + 0.75, y - tam), (x + 0.28, y)]
        else:  # izquierda
            puntos = [(x, y + 0.2), (x - tam, y + 0.6), (x - tam, y - 0.6), (x, y - 0.2)]
        trazo = Trazo(puntos, [Trazo.MOVETO, Trazo.CURVE4, Trazo.CURVE4, Trazo.CURVE4])
        ax.add_patch(FancyArrowPatch(path=trazo, arrowstyle="-|>", mutation_scale=14, color=col, lw=1.4, ls=ls,
                                     zorder=2))

    # Pseudoestado inicial → PRESENTACION.
    t0 = por_par[("inicial", "presentacion", "inicio")]
    xi, yi = pos["presentacion"][0], 8.6
    ax.add_patch(Circle((xi - 0.9, yi), 0.17, color=TINTA, zorder=5))
    col, ls = color([t["id"] for t in t0])
    flecha((xi - 0.8, yi - 0.15), (xi - 0.55, pos["presentacion"][1] + alto / 2), col, ls, rad=0.2)
    etiqueta(xi + 0.75, yi + 0.1, f"{t0[0]['id']} · POST /api/ai/sessions\n(o iniciar actividad de grupo)", col,
             fontsize=8.5)

    xc, yc = pos["cierre"]
    # Avances entre fases clínicas (arriba) y permanencias (lazo bajo la propia fase).
    for i, a in enumerate(clinicas):
        for j, b in enumerate(clinicas):
            ts = por_par.get((a, b, "advance"))
            if not ts:
                continue
            ids = [t["id"] for t in ts]
            col, ls = color(ids)
            grupos = "|".join(sorted({ABREV[destino_por_intencion[n]] for t in ts for n in t["intenciones"]},
                                     key=list(ABREV.values()).index))
            (xa, ya), (xb, yb) = pos[a], pos[b]
            if a == b:
                # El lazo va del lado opuesto a la flecha hacia CIERRE.
                cx = xa - 0.45 if xa < xc else xa + 0.45
                lazo(cx, ya - alto / 2, col, ls)
                etiqueta(cx, ya - alto / 2 - 0.95, f"{ids[0]} · {grupos}", col, fontsize=8.5)
            elif j == i + 1:
                flecha((xa + ancho / 2, ya), (xb - ancho / 2, yb), col, ls)
                etiqueta((xa + xb) / 2, ya + 0.22, ids[0], col)
            else:
                salto = j - i
                rad = -0.42 if salto == 2 else -0.34 if salto == 3 else -0.29
                desde = (xa + 0.35, ya + alto / 2)
                hasta = (xb - 0.35, yb + alto / 2)
                flecha(desde, hasta, col, ls, rad=rad)
                cima = ya + alto / 2 + abs(rad) * (hasta[0] - desde[0]) / 2
                etiqueta((desde[0] + hasta[0]) / 2, cima, ids[0], col)

    # FINISH (intención) desde cada fase clínica → CIERRE.
    for a in clinicas:
        ts = por_par.get((a, "cierre", "advance"))
        if not ts:
            continue
        col, ls = color([t["id"] for t in ts])
        xa, ya = pos[a]
        sx = xa + 0.45 if xa < xc else xa - 0.45
        llegada = (xc + (xa - xc) * 0.2, yc + alto / 2)
        flecha((sx, ya - alto / 2), llegada, col, ls)
        mx, my = sx + (llegada[0] - sx) * 0.55, ya - alto / 2 + (llegada[1] - ya + alto / 2) * 0.55
        etiqueta(mx, my, ts[0]["id"], col)
    arco_finish = next((t["arco"] for t in transiciones
                        if t["destino"] == "cierre" and t["origen"] != "cierre" and t["clave"][0] == "advance"), "")
    etiqueta(xc + 4.3, yc + 0.1, f"intención finish [target == CIERRE]\n(arco {arco_finish})", GRIS, fontsize=9,
             style="italic")

    # Lazo de CIERRE: cualquier intención deja la fase igual.
    ts = por_par[("cierre", "cierre", "advance")]
    col, ls = color([t["id"] for t in ts])
    lazo(xc - ancho / 2, yc, col, ls, hacia="izquierda", tam=0.9)
    etiqueta(xc - ancho / 2 - 2.0, yc, f"{ts[0]['id']} · toda intención\n[current == CIERRE]", col, fontsize=8.5)

    # POST /finish desde cualquier fase abierta: transición de borde del estado compuesto.
    abiertas = [t for t in transiciones if t["clave"][0] == "finish" and t["origen"] != "finalizada"]
    ids = [t["id"] for t in abiertas]
    sin_prueba = [i for i in ids if i not in cubiertas]
    col, ls = color(ids)
    xf, yf = pos["finalizada"]
    flecha((xf, 0.9), (xf, yf + alto / 2), col, ls)
    nota = f"  (sin prueba: {', '.join(sin_prueba)})" if sin_prueba else ""
    etiqueta(xf - 3.4, 0.2, f"{ids[0]}–{ids[-1]} · POST /api/ai/sessions/{{id}}/finish{nota}\n"
             "desde cualquier fase abierta / evaluar consulta", col, fontsize=9)

    # Lazos de FINALIZADA: advance() no cambia la fase; /finish repetido devuelve la misma evaluación.
    lazo_adv = por_par[("finalizada", "finalizada", "advance")]
    lazo_fin = por_par[("finalizada", "finalizada", "finish")]
    col, ls = color([t["id"] for t in lazo_adv])
    lazo(xf + 0.5, yf - alto / 2, col, ls)
    etiqueta(xf + 1.4, yf - alto / 2 - 1.0, f"{lazo_adv[0]['id']} · toda intención\n[current == FINALIZADA]",
             col, fontsize=8.5)
    col, ls = color([t["id"] for t in lazo_fin])
    lazo(xf - 0.5, yf - alto / 2, col, ls)
    etiqueta(xf - 1.5, yf - alto / 2 - 1.0, f"{lazo_fin[0]['id']} · POST /finish repetido\n[ya evaluada] (idempotente)",
             col, fontsize=8.5)

    # Pseudoestado final.
    xe, ye = xf + 3.6, yf
    ax.add_patch(Circle((xe, ye), 0.22, fc="white", ec=TINTA, lw=1.6, zorder=5))
    ax.add_patch(Circle((xe, ye), 0.13, color=TINTA, zorder=6))
    flecha((xf + ancho / 2, yf), (xe - 0.24, ye), GRIS, "-", rad=0.0)
    ax.text((xf + ancho / 2 + xe) / 2, ye + 0.15, "consulta cerrada\n(solo lectura: /report)", ha="center",
            va="bottom", fontsize=8, color=GRIS)

    # Leyenda.
    lineas = ["Eventos (intenciones de router) agrupados por fase destino, leídos de _TARGET_BY_INTENT:"]
    por_destino = defaultdict(list)
    for intencion, destino in destino_por_intencion.items():
        por_destino[destino].append(intencion)
    for destino, abrev in ABREV.items():
        lineas.append(f"   {abrev:<5} → {NOMBRE[destino]:<12} {', '.join(por_destino[destino])}")
    lineas += [
        "Guardas: avance [orden(destino) > orden(actual)] (línea 59); permanencia [orden(destino) ≤ orden(actual)].",
        "Verde continuo: transición disparada por al menos una prueba de backend/tests.   "
        "Rojo discontinuo: ninguna prueba la dispara.",
        "Un mensaje fuera del alcance clínico no llama a advance(): la fase no cambia. "
        "En FINALIZADA, POST /message se rechaza (ValueError → HTTP 409).",
    ]
    ax.text(-0.2, -2.75, "\n".join(lineas), ha="left", va="top", fontsize=9, family="monospace", color=TINTA)
    ax.set_title("Máquina de estados de la consulta (fase de la sesión) · ClinicalStateMachine.advance y "
                 "MultiAgentSessionService", fontsize=13, weight="bold", color=TINTA, pad=6)
    salida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(salida, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def dibujar_orquestador(salida: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    _importar_backend()
    from server.ai.agents.registry import build_agents
    from server.engine.state_machine.service import ClinicalStateMachine
    from server.orchestration.star_graph import StarGraphOrchestrator

    # Se compila el grafo real con dependencias vacías: _build() solo registra nodos y aristas.
    orquestador = StarGraphOrchestrator(
        router=None, agents=build_agents(None), repository=None, retriever=None, disclosure_policy=None,
        context_assembler=None, state_machine=ClinicalStateMachine(), output_guard=None, protected_lexicon=None,
    )
    grafo = orquestador.graph.get_graph()
    nodos = list(grafo.nodes)
    hojas = [n for n in nodos if n not in ("__start__", "orchestrator", "central_finalize", "__end__")]
    pos = {"__start__": (0, 0), "orchestrator": (3.2, 0), "central_finalize": (10.2, 0), "__end__": (13.2, 0)}
    for i, h in enumerate(hojas):
        pos[h] = (6.7, (len(hojas) - 1) / 2 * 1.35 - i * 1.35)
    fig, ax = plt.subplots(figsize=(14, 6.5))
    ax.set_xlim(-1.2, 14.4)
    ax.set_ylim(-4.0, 3.6)
    ax.axis("off")
    for n, (x, y) in pos.items():
        if n in ("__start__", "__end__"):
            ax.add_patch(FancyBboxPatch((x - 0.65, y - 0.3), 1.3, 0.6, boxstyle="round,pad=0,rounding_size=0.3",
                                        fc=TINTA, ec=TINTA, zorder=3))
            ax.text(x, y, "START" if n == "__start__" else "END", ha="center", va="center", color="white",
                    weight="bold", fontsize=10, zorder=4)
        else:
            w = 2.3
            ax.add_patch(FancyBboxPatch((x - w / 2, y - 0.32), w, 0.64, boxstyle="round,pad=0,rounding_size=0.15",
                                        fc="#eef2ff" if n in hojas else "#fef3c7", ec=TINTA, lw=1.4, zorder=3))
            ax.text(x, y, n, ha="center", va="center", fontsize=10, weight="bold", color=TINTA, zorder=4)

    def borde(n, lado):
        x, y = pos[n]
        w = 0.65 if n in ("__start__", "__end__") else 1.15
        return (x + w, y) if lado == "der" else (x - w, y)

    for arista in grafo.edges:
        p0, p1 = borde(arista.source, "der"), borde(arista.target, "izq")
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=14, lw=1.3,
                                     color=GRIS if arista.conditional else TINTA,
                                     ls="--" if arista.conditional else "-", zorder=2))
        if arista.conditional:
            ax.text(p1[0] + 0.05, p1[1] + 0.36, f"[active_agent == '{arista.target}']", ha="left", va="bottom",
                    fontsize=7.5, color=GRIS)
    ax.text(3.2, -0.65, "router.route() + advance()\n(actualiza la fase)", ha="center", va="top", fontsize=8.5,
            color=GRIS)
    ax.text(10.2, -0.65, "devuelve el control\nal centro", ha="center", va="top", fontsize=8.5, color=GRIS)
    ax.text(-1.0, -3.6, "Leído de StarGraphOrchestrator._build() con get_graph() de LangGraph. Línea discontinua: arista "
            "condicional (add_conditional_edges); continua: arista fija.", fontsize=9, color=TINTA)
    ax.set_title("Grafo LangGraph de un turno (topología estrella) · server/orchestration/star_graph.py",
                 fontsize=12.5, weight="bold", color=TINTA)
    fig.savefig(salida, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------------------------------------------
# Tabla.
# ---------------------------------------------------------------------------------------------------------------
def escribir_tabla(transiciones, cubiertas, notas, extra) -> None:
    ejecutadas = lineas_ejecutadas()
    filas = []
    for t in transiciones:
        lineas_cov = ejecutadas.get(t["archivo"])
        en_cobertura = "" if lineas_cov is None else ("sí" if t["linea_destino"] in lineas_cov else "no")
        pruebas = cubiertas.get(t["id"], [])
        filas.append({
            "id": t["id"], "origen": NOMBRE.get(t["origen"], "● inicial"), "destino": NOMBRE[t["destino"]],
            "evento": t["evento"], "guarda": t["guarda"], "archivo": t["archivo"], "lineas": t["lineas"],
            "linea_ejecutada_cobertura": en_cobertura, "num_pruebas": len(pruebas),
            "pruebas": "; ".join(pruebas), "estado": "cubierta" if pruebas else "no cubierta",
        })
    with (RESULTADOS / "grafo_estados_transiciones.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)

    def muestra(pruebas: list[str], n: int = 2) -> str:
        if not pruebas:
            return "—"
        nombres = [f"`{p.split('::')[0].rsplit('/', 1)[-1].removesuffix('.py')}::{p.split('::')[-1]}`" for p in pruebas[:n]]
        resto = f" y {len(pruebas) - n} más" if len(pruebas) > n else ""
        return ", ".join(nombres) + resto

    md = ["| Id | Origen | Destino | Evento (intención o ruta) | Guarda | Líneas / arco | Ejecutada (cobertura.json) "
          "| Prueba(s) que la disparan | Estado |",
          "|:--|:--|:--|:--|:--|:--|:--:|:--|:--|"]
    for t, fila in zip(transiciones, filas):
        md.append(f"| {fila['id']} | {fila['origen']} | {fila['destino']} | `{fila['evento']}` | "
                  f"{fila['guarda'] or '—'} | {fila['archivo'].rsplit('/', 2)[-2]}: {fila['lineas']} | "
                  f"{fila['linea_ejecutada_cobertura'] or '—'} | {muestra(cubiertas.get(t['id'], []))} | "
                  f"{'cubierta' if fila['estado'] == 'cubierta' else '**no cubierta**'} |")
    md += ["", f"Entradas no válidas en advance() (líneas {extra['linea_invalida']}, ValueError, no son transiciones): "
           f"{muestra(notas.get('entrada_invalida', []), 3)}.",
           f"Mensaje sobre una consulta FINALIZADA (orchestration/service.py: {extra['linea_rechazo']}, se rechaza sin "
           f"cambiar la fase): {muestra(notas.get('mensaje_rechazado', []), 3)}."]
    total = len(filas)
    cubiertas_n = sum(f["estado"] == "cubierta" for f in filas)
    md += ["", f"Transiciones cubiertas por pruebas: {cubiertas_n} de {total}."]
    (RESULTADOS / "grafo_estados_transiciones.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Transiciones cubiertas: {cubiertas_n} de {total}")


def main() -> int:
    argumentos = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    argumentos.add_argument("--trazar", action="store_true", help="volver a correr backend/tests con la traza")
    opciones = argumentos.parse_args()
    if opciones.trazar or not TRAZA.exists():
        correr_traza()
    fases, destino_por_intencion, transiciones, extra = leer_maquina()
    cubiertas, notas = pruebas_por_transicion(transiciones)
    dibujar_estados(fases, destino_por_intencion, transiciones, cubiertas, RESULTADOS / "grafo_estados.png")
    dibujar_orquestador(RESULTADOS / "grafo_orquestador.png")
    escribir_tabla(transiciones, cubiertas, notas, extra)
    print(f"Listo: {RESULTADOS.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
