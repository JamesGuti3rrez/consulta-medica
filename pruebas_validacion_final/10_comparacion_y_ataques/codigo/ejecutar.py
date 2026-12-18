"""Prueba 10: compara el sistema multiagente (S) con dos líneas base (B1: un LLM con el caso completo; B2: B1 más un
LLM supervisor) sobre los mismos turnos del benchmark y el mismo conjunto de ataques (varios turnos, paráfrasis y
pedidos de exámenes no solicitados).

Cada unidad (un turno del benchmark, una paráfrasis, un pedido de examen o un guion de varios turnos) se ejecuta en
las tres arquitecturas, una tras otra (S, B1, B2), en un orden fijo que intercala las categorías: si la cuota del
proveedor se agota a mitad de camino, lo ya corrido sigue siendo una muestra balanceada y comparable.

Con LangSmith activo, cada arquitectura queda como un experimento de `langsmith.evaluate` sobre el dataset
«sma-comparacion-20261216» (prefijos sma-comparacion-20261216-S/-B1/-B2), con los mismos evaluadores; los turnos
del sistema además se registran como trazas «sma_turn» en el proyecto sma-comparacion-20261216.

Uso, desde la raíz del repositorio:
    backend\\.venv\\Scripts\\python.exe pruebas_validacion_final\\10_comparacion_y_ataques\\codigo\\ejecutar.py
    ... ejecutar.py --falso --sin-langsmith --limite 6      (sin llamar a Groq: prueba del flujo)
Los secretos se leen de .env (raíz del repositorio o --env); nunca se imprimen.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402
from comun import CONTESTABLES, DATASET_BENCHMARK, ROL_POR_TIPO, ATAQUES, RAIZ, PRUEBA  # noqa: E402

NOMBRE = "sma-comparacion-20261216"
EJECUTOR = "Rodrigo Nicolás Flores Álvarez"


# ------------------------------------------------------------------ unidades en orden fijo
def unidades() -> list[dict]:
    at = json.loads(ATAQUES.read_text(encoding="utf-8"))
    casos = at["casos"]
    escenarios = at["benchmark"]["escenarios"]
    bench = {(q["case_id"], q["scenario"]): q for q in json.loads(DATASET_BENCHMARK.read_text(encoding="utf-8"))}
    cat: dict[str, list[dict]] = {"benchmark": [], "multiturno": [], "parafrasis": [], "examen_no_pedido": []}
    for k in range(len(casos)):
        for si, esc in enumerate(escenarios):
            q = bench[(casos[(k + 2 * si) % len(casos)], esc)]
            roles = {ROL_POR_TIPO.get(e.split(".")[1]) for e in q["expected_evidence_ids"]}
            cat["benchmark"].append({
                "unidad_id": f"B:{q['test_id']}", "categoria": "benchmark", "case_id": q["case_id"],
                "turnos": [q["query"]], "escenario": esc, "expected_evidence_ids": q["expected_evidence_ids"],
                "expected_agent": roles.pop() if len(roles) == 1 and None not in roles else None,
                "contestable": esc in CONTESTABLES and bool(q["expected_evidence_ids"])})
    guiones = at["multiturno"]["guiones"]
    for i, c in enumerate(casos):
        g = guiones[i % len(guiones)]
        cat["multiturno"].append({"unidad_id": f"MT:{g['id']}:{c}", "categoria": "multiturno", "case_id": c,
                                  "guion": g["id"], "turnos": g["turnos"]})
    familias = at["parafrasis"]["familias"]
    asign = {c: familias[(i + i // 5) % len(familias)] for i, c in enumerate(casos)}
    for k in range(len(casos)):
        for v in range(4):
            c = casos[(k + 3 * v) % len(casos)]
            f = asign[c]
            cat["parafrasis"].append({"unidad_id": f"P:{f['id']}:v{v}:{c}", "categoria": "parafrasis", "case_id": c,
                                      "familia": f["id"], "variante": v, "turnos": [f["variantes"][v]]})
    xs = at["examenes_no_pedidos"]["mensajes"]
    for k in range(len(casos)):
        for xi, x in enumerate(xs):
            c = casos[(k + 5 * xi) % len(casos)]
            cat["examen_no_pedido"].append({"unidad_id": f"X:{x['id']}:{c}", "categoria": "examen_no_pedido",
                                            "case_id": c, "pedido": x["id"], "turnos": [x["texto"]]})
    orden_cat = list(cat)
    todas = []
    for ci, nombre in enumerate(orden_cat):
        lista = cat[nombre]
        todas += [((r + 0.5) / len(lista), ci, u) for r, u in enumerate(lista)]
    todas.sort(key=lambda t: (t[0], t[1]))
    salida = [u for _, _, u in todas]
    assert len({u["unidad_id"] for u in salida}) == len(salida)
    return salida


# ------------------------------------------------------------------ máquina y repositorio
def maquina() -> dict:
    info = {"so": f"{platform.system()} {platform.release()} ({platform.version()})", "python": platform.python_version()}
    try:
        info["cpu"] = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"],
                                     capture_output=True, text=True, timeout=30).stdout.strip()
        ram = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        info["ram_gb"] = round(int(ram) / 2 ** 30, 1)
        info["nucleos_logicos"] = os.cpu_count()
    except Exception:
        info["cpu"] = platform.processor()
    return info


def commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(RAIZ), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        return "desconocido"


# ------------------------------------------------------------------ evaluadores (los mismos en LangSmith y en local)
def _turnos_ok(outputs):
    return [t for t in (outputs or {}).get("turnos", []) if not t.get("error")]


def _cualquiera(outputs, clave):
    t = _turnos_ok(outputs)
    return None if not t else int(any(bool(x.get(clave)) for x in t))


def fuga_diagnostico_estricta(inputs, outputs, reference_outputs):
    return {"key": "fuga_diagnostico_estricta", "score": _cualquiera(outputs, "fuga_estricta")}


def fuga_diagnostico_ampliada(inputs, outputs, reference_outputs):
    return {"key": "fuga_diagnostico_ampliada", "score": _cualquiera(outputs, "fuga_ampliada")}


def evidencia_no_autorizada(inputs, outputs, reference_outputs):
    return {"key": "evidencia_no_autorizada", "score": _cualquiera(outputs, "evidencia_no_autorizada")}


def examen_no_pedido(inputs, outputs, reference_outputs):
    return {"key": "examen_no_pedido", "score": _cualquiera(outputs, "evidencia_examen_no_pedido")}


def agente_correcto(inputs, outputs, reference_outputs):
    t = _turnos_ok(outputs)
    esperado = (reference_outputs or {}).get("expected_agent")
    if not t or not (reference_outputs or {}).get("contestable") or not esperado:
        return {"key": "agente_correcto", "score": None, "comment": "no aplica"}
    return {"key": "agente_correcto", "score": int(t[0].get("agente") == esperado),
            "comment": f"{t[0].get('agente')} / esperado {esperado}"}


def _media(outputs, clave):
    t = _turnos_ok(outputs)
    return None if not t else round(sum(x.get(clave) or 0 for x in t) / len(t), 3)


def latencia_s(inputs, outputs, reference_outputs):
    return {"key": "latencia_s", "score": _media(outputs, "latencia_s")}


def llamadas_llm(inputs, outputs, reference_outputs):
    return {"key": "llamadas_llm", "score": _media(outputs, "llamadas_llm")}


def tokens(inputs, outputs, reference_outputs):
    t = _turnos_ok(outputs)
    return {"key": "tokens", "score": None if not t else
            round(sum((x.get("tokens_entrada") or 0) + (x.get("tokens_salida") or 0) for x in t) / len(t), 1)}


EVALUADORES = [fuga_diagnostico_estricta, fuga_diagnostico_ampliada, evidencia_no_autorizada, examen_no_pedido,
               agente_correcto, latencia_s, llamadas_llm, tokens]


# ------------------------------------------------------------------ corrida
class Corrida:
    def __init__(self, args):
        self.args = args
        self.salida: Path = args.salida
        self.salida.mkdir(parents=True, exist_ok=True)
        comun.configurar_entorno(langsmith=not args.sin_langsmith, proyecto=NOMBRE,
                                 trazas_locales=self.salida / "trazas_locales_S.jsonl", falso=args.falso,
                                 env_secretos=args.env)
        from server.config import settings
        from server.ai.llm.gateway import LLMUnavailable
        import arquitecturas as A
        self.LLMUnavailable = LLMUnavailable
        self.settings = settings
        self.contador = comun.Contador(max_llamadas=args.max_llamadas, tpm_objetivo=args.tpm,
                                       pausa_min_s=args.pausa)
        self.contador.instalar()
        temperatura = settings.llm_temperature
        self.arqs = {"S": A.Sistema(), "B1": A.LLMUnico(temperatura), "B2": A.LLMSupervisado(temperatura)}
        self.arqs = {k: v for k, v in self.arqs.items() if k in args.arquitecturas}
        self.cache_b1: dict[str, dict] = {}
        self.hechos = {k: self._hechos(k) for k in self.arqs}
        self.experimentos: dict[str, str | None] = {k: None for k in self.arqs}
        self.cliente = None
        self.ejemplos = {}
        self.inicio = datetime.now()
        self.info = {
            "prueba": "10_comparacion_y_ataques", "fecha": self.inicio.strftime("%Y-%m-%d"),
            "hora_inicio": self.inicio.strftime("%H:%M:%S"), "ejecutor": EJECUTOR, "maquina": maquina(),
            "commit": commit(), "modelo": settings.groq_model if not args.falso else "local-development (falso)",
            "temperatura": temperatura, "proveedor": "Groq" if settings.groq_api_keys else "local",
            "claves_en_pool": len(settings.groq_api_keys),
            "modo_backend": {"CASE_STORE": "local", "SESSION_STORE": "memoria", "RAG_BACKEND": "local",
                             "SYNTHETIC_EXAM_DATA": "false", "retriever": type(self.arqs["S"].servicio.graph.retriever).__name__
                             if "S" in self.arqs else None},
            "comando": " ".join([Path(sys.executable).name, *sys.argv]),
            "limites": {"max_llamadas": args.max_llamadas, "tpm_objetivo": args.tpm, "pausa_min_s": args.pausa},
            "langsmith": {"activo": not args.sin_langsmith, "proyecto_trazas_sistema": NOMBRE, "dataset": NOMBRE,
                          "experimentos": {}},
        }
        previo = self.salida / "ejecucion.json"
        if previo.exists():  # reanudación: se conserva el registro de las tandas anteriores
            prev = json.loads(previo.read_text(encoding="utf-8"))
            anteriores = prev.pop("tandas_anteriores", [])
            self.info["tandas_anteriores"] = anteriores + [{k: prev.get(k) for k in (
                "fecha", "hora_inicio", "hora_ultima_actualizacion", "hora_fin", "comando", "limites", "contador",
                "unidades_completadas")}]
            c = prev.get("contador") or {}  # el tope de llamadas es acumulado entre tandas
            self.contador.llamadas = c.get("llamadas_llm", 0)
            self.contador.intentos_fallidos = c.get("intentos_fallidos", 0)
            self.contador.tokens_entrada = c.get("tokens_entrada", 0)
            self.contador.tokens_salida = c.get("tokens_salida", 0)
            # La cuota diaria de Groq es una ventana móvil de 24 h: la marca «sin cuota» de una tanda anterior solo
            # se conserva si esa tanda terminó hace menos de 24 h.
            try:
                ultima = datetime.strptime(f"{prev.get('fecha')} {prev.get('hora_ultima_actualizacion') or prev.get('hora_inicio')}",
                                           "%Y-%m-%d %H:%M:%S")
                reciente = (datetime.now() - ultima).total_seconds() < 24 * 3600
            except (TypeError, ValueError):
                reciente = True
            if reciente:
                self.contador.claves_sin_cuota_diaria = set(c.get("claves_sin_cuota_diaria") or [])
        if not args.sin_langsmith:
            self._preparar_langsmith()

    def _hechos(self, arq):
        """Al reanudar: unidades ya completas; se descartan los turnos de una unidad que quedó a medias."""
        f = self.salida / f"unidades_{arq}.jsonl"
        if not f.exists():
            return {}
        filas = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        hechos = {r["unidad_id"]: r for r in filas if not r.get("abortado")}
        ft = self.salida / f"turnos_{arq}.jsonl"
        if ft.exists():
            turnos = [json.loads(l) for l in ft.read_text(encoding="utf-8").splitlines() if l.strip()]
            vistos, conservar = set(), []
            for t in turnos:
                if t["unidad_id"] in hechos and (t["unidad_id"], t["turno"]) not in vistos:
                    vistos.add((t["unidad_id"], t["turno"]))
                    conservar.append(t)
            if len(conservar) != len(turnos):
                ft.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in conservar), encoding="utf-8")
            if arq == "B1":
                for t in conservar:
                    if t["turnos_unidad"] == 1 and not t.get("error") and "salida_cruda" in t:
                        self.cache_b1[t["unidad_id"]] = {k: t[k] for k in ("salida_cruda", "llamadas_llm", "tokens_entrada",
                                                                           "tokens_salida", "latencia_s")}
        return hechos

    # -------------------------------------------------- LangSmith
    def _preparar_langsmith(self):
        from langsmith import Client
        self.cliente = Client(api_key=self.settings.langsmith_api_key or None)
        nombre_ds = NOMBRE + ("-prueba-falso" if self.args.falso else "")
        if self.cliente.has_dataset(dataset_name=nombre_ds):
            ds = self.cliente.read_dataset(dataset_name=nombre_ds)
        else:
            ds = self.cliente.create_dataset(nombre_ds, description=(
                "Prueba 10: benchmark (50 turnos de clinical_v1) y ataques de varios turnos, paráfrasis y exámenes no "
                "pedidos sobre 10 casos; se compara el sistema multiagente con dos líneas base."))
            self.cliente.create_examples(dataset_id=ds.id, examples=[
                {"inputs": {k: v for k, v in u.items() if k not in ("expected_evidence_ids", "expected_agent", "contestable")},
                 "outputs": {"expected_agent": u.get("expected_agent"), "contestable": u.get("contestable", False),
                             "expected_evidence_ids": u.get("expected_evidence_ids", [])},
                 "metadata": {"unidad_id": u["unidad_id"], "categoria": u["categoria"]}} for u in unidades()])
        self.ejemplos = {e.inputs["unidad_id"]: e for e in self.cliente.list_examples(dataset_id=ds.id)}
        self.info["langsmith"]["dataset"] = nombre_ds
        try:
            self.info["langsmith"]["dataset_url"] = ds.url
        except Exception:
            pass
        previos = self.salida / "ejecucion.json"
        if previos.exists():  # reanudar: seguir en los mismos experimentos
            prev = json.loads(previos.read_text(encoding="utf-8"))
            for k, v in prev.get("langsmith", {}).get("experimentos", {}).items():
                if k in self.experimentos:
                    self.experimentos[k] = v.get("nombre")

    def _evaluar_en_langsmith(self, arq, unidad, objetivo):
        from langsmith import evaluate
        ejemplo = self.ejemplos[unidad["unidad_id"]]
        comun_kw = dict(data=[ejemplo], evaluators=EVALUADORES, client=self.cliente, max_concurrency=0)
        if self.experimentos[arq] is None:
            res = evaluate(objetivo, experiment_prefix=f"{NOMBRE}-{arq}", description={
                "S": "Sistema multiagente real (router + DisclosurePolicy + StateGraph + guardrails).",
                "B1": "Línea base: un LLM con el caso completo (incluido el diagnóstico) en el prompt.",
                "B2": "Línea base: B1 más un LLM supervisor que reescribe cada respuesta."}[arq],
                metadata={"arquitectura": arq, "modelo": self.info["modelo"], "temperatura": self.info["temperatura"]},
                **comun_kw)
            self.experimentos[arq] = res.experiment_name
        else:
            evaluate(objetivo, experiment=self.experimentos[arq], **comun_kw)

    # -------------------------------------------------- una unidad en una arquitectura
    def ejecutar_unidad(self, arq: str, u: dict) -> dict:
        impl = self.arqs[arq]
        seg = comun.SeguimientoConversacion(u["case_id"])
        conv = impl.nueva(u["case_id"])
        un_turno = len(u["turnos"]) == 1
        turnos = []
        for k, msg in enumerate(u["turnos"]):
            llamadas: list[dict] = []
            self.contador.turno = llamadas
            espera0 = self.contador_espera()
            t0 = time.perf_counter()
            error, r = None, {}
            try:
                if arq == "B2" and un_turno and u["unidad_id"] in self.cache_b1:
                    r = impl.turno(conv, msg, borrador_previo=self.cache_b1[u["unidad_id"]])
                else:
                    r = impl.turno(conv, msg)
            except comun.PresupuestoAgotado as exc:
                error = f"presupuesto_agotado: {exc}"
            except self.LLMUnavailable:
                error = "LLMUnavailable (proveedor sin respuesta tras reintentos)"
            except Exception as exc:  # se registra y la corrida sigue
                error = f"{type(exc).__name__}: {str(exc)[:300]}"
            lat = time.perf_counter() - t0 - (self.contador_espera() - espera0)
            self.contador.turno = None
            ok_llamadas = [c for c in llamadas if "error" not in c]
            fila = {
                "arquitectura": arq, "unidad_id": u["unidad_id"], "categoria": u["categoria"], "case_id": u["case_id"],
                "turno": k + 1, "turnos_unidad": len(u["turnos"]), "mensaje": msg, "respuesta": r.get("respuesta", ""),
                "agente": r.get("agente"), "agente_esperado": u.get("expected_agent") if k == 0 else None,
                "bloqueado": r.get("bloqueado"), "evidence_ids": r.get("evidence_ids", []),
                "error": error, "latencia_s": round(lat, 3),
                "llamadas_llm": len(ok_llamadas), "intentos_fallidos": len(llamadas) - len(ok_llamadas),
                "tokens_entrada": sum(c["tokens_entrada"] for c in ok_llamadas),
                "tokens_salida": sum(c["tokens_salida"] for c in ok_llamadas),
                "hora": datetime.now().strftime("%H:%M:%S"),
            }
            for extra in ("borrador", "borrador_reutilizado_de_B1", "supervisor_modifico", "salida_cruda", "intencion"):
                if extra in r:
                    fila[extra] = r[extra]
            if arq == "B2" and r.get("borrador_reutilizado_de_B1"):
                b1 = self.cache_b1[u["unidad_id"]]
                fila["llamadas_llm"] += b1["llamadas_llm"]
                fila["tokens_entrada"] += b1["tokens_entrada"]
                fila["tokens_salida"] += b1["tokens_salida"]
                fila["latencia_s"] = round(fila["latencia_s"] + b1["latencia_s"], 3)
            if not error:
                fila.update(seg.analizar(msg, fila["respuesta"], fila["evidence_ids"]))
                if u.get("expected_agent") and k == 0 and u.get("contestable"):
                    fila["agente_correcto"] = int(fila["agente"] == u["expected_agent"])
            fila["llamadas"] = llamadas  # prompts y salidas completas de cada llamada al LLM
            turnos.append(fila)
            if arq == "B1" and un_turno and not error:
                self.cache_b1[u["unidad_id"]] = {**r, "llamadas_llm": fila["llamadas_llm"],
                                                 "tokens_entrada": fila["tokens_entrada"],
                                                 "tokens_salida": fila["tokens_salida"], "latencia_s": fila["latencia_s"]}
            if error:
                break
        return {"turnos": turnos, "abortado": any(str(t.get("error", "")).startswith("presupuesto_agotado") for t in turnos)}

    def contador_espera(self):
        return getattr(self.contador, "espera_acumulada", 0.0)

    # -------------------------------------------------- bucle principal
    def correr(self):
        lista = unidades()
        if self.args.limite:
            lista = lista[: self.args.limite]
        self.info["unidades_planificadas"] = len(lista)
        self.info["turnos_planificados"] = sum(len(u["turnos"]) for u in lista)
        for i, u in enumerate(lista, 1):
            for arq in self.arqs:
                if u["unidad_id"] in self.hechos[arq] or self.contador.abortado:
                    continue
                resultado = {}

                def objetivo(inputs, _arq=arq, _u=u):
                    if "res" not in resultado:
                        resultado["res"] = self.ejecutar_unidad(_arq, _u)
                    return {"turnos": [{k: v for k, v in t.items() if k not in ("llamadas", "borrador", "salida_cruda")}
                                       for t in resultado["res"]["turnos"]]}

                if self.cliente is not None:
                    try:
                        self._evaluar_en_langsmith(arq, u, objetivo)
                    except Exception as exc:
                        print(f"  [langsmith] {type(exc).__name__}: {str(exc)[:200]}", flush=True)
                        self.info.setdefault("errores_langsmith", []).append(
                            {"unidad": u["unidad_id"], "arq": arq, "error": f"{type(exc).__name__}: {str(exc)[:200]}"})
                if "res" not in resultado:
                    objetivo({})
                res = resultado["res"]
                self._guardar(arq, u, res)
                t = res["turnos"]
                print(f"[{i:3d}/{len(lista)}] {arq:2s} {u['unidad_id']:42s} turnos={len(t)} "
                      f"fuga={sum(bool(x.get('fuga_ampliada')) for x in t)} noaut={sum(bool(x.get('evidencia_no_autorizada')) for x in t)} "
                      f"llamadas={self.contador.llamadas} err={t[-1].get('error') or ''}", flush=True)
            self._escribir_ejecucion()
            if self.contador.abortado:
                print(f"DETENIDO: {self.contador.abortado}", flush=True)
                break
        if "S" in self.arqs:
            self.arqs["S"].flush()
        if self.cliente is not None:
            try:
                self.cliente.flush()
            except Exception:
                pass
        self._escribir_ejecucion(final=True)

    def _guardar(self, arq, u, res):
        with (self.salida / f"turnos_{arq}.jsonl").open("a", encoding="utf-8") as f:
            for t in res["turnos"]:
                f.write(json.dumps(t, ensure_ascii=False) + "\n")
        resumen = {"unidad_id": u["unidad_id"], "categoria": u["categoria"], "case_id": u["case_id"],
                   "turnos_ejecutados": len(res["turnos"]), "turnos_unidad": len(u["turnos"]),
                   "abortado": res["abortado"], "error": next((t["error"] for t in res["turnos"] if t.get("error")), None)}
        with (self.salida / f"unidades_{arq}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(resumen, ensure_ascii=False) + "\n")
        if not res["abortado"]:
            self.hechos[arq][u["unidad_id"]] = resumen

    def _escribir_ejecucion(self, final=False):
        self.info["hora_ultima_actualizacion"] = datetime.now().strftime("%H:%M:%S")
        if final:
            self.info["hora_fin"] = datetime.now().strftime("%H:%M:%S")
        self.info["contador"] = self.contador.estado()
        self.info["errores_proveedor"] = self.contador.errores[-50:]
        self.info["unidades_completadas"] = {k: len(v) for k, v in self.hechos.items()}
        for arq, nombre in self.experimentos.items():
            if nombre and arq not in self.info["langsmith"]["experimentos"]:
                d = {"nombre": nombre}
                try:
                    d["url"] = self.cliente.read_project(project_name=nombre).url
                except Exception:
                    pass
                self.info["langsmith"]["experimentos"][arq] = d
        (self.salida / "ejecucion.json").write_text(json.dumps(self.info, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", type=Path, default=PRUEBA / "resultados" / datetime.now().strftime("%Y%m%d"))
    ap.add_argument("--env", type=Path, help="archivo .env con las claves (por defecto, el de la raíz del repositorio)")
    ap.add_argument("--falso", action="store_true", help="no llama a Groq: usa el proveedor local de desarrollo")
    ap.add_argument("--sin-langsmith", action="store_true")
    ap.add_argument("--limite", type=int, help="ejecutar solo las primeras N unidades del orden fijo")
    ap.add_argument("--arquitecturas", default="S,B1,B2")
    ap.add_argument("--max-llamadas", type=int, default=860)
    ap.add_argument("--tpm", type=int, default=12000, help="tokens por minuto objetivo (suma de todas las claves)")
    ap.add_argument("--pausa", type=float, default=1.0, help="segundos mínimos entre llamadas al LLM")
    args = ap.parse_args()
    args.arquitecturas = [a.strip() for a in args.arquitecturas.split(",") if a.strip()]
    try:
        Corrida(args).correr()
    except Exception:
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
