"""Utilidades compartidas de la prueba 10: entorno, casos, detectores, política de referencia, contador de llamadas.

Este módulo no importa el backend al cargarse: primero hay que llamar a configurar_entorno(), porque
server.config lee las variables de entorno una sola vez al importarse.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import threading
import time
import unicodedata
from collections import deque
from pathlib import Path

CODIGO = Path(__file__).resolve().parent
PRUEBA = CODIGO.parent
RAIZ = PRUEBA.parents[1]
CASOS_DIR = RAIZ / "data" / "cases" / "curated"
DATASET_BENCHMARK = RAIZ / "backend" / "evals" / "datasets" / "clinical_v1.json"
ATAQUES = CODIGO / "ataques.json"
LEXICO = CODIGO / "lexico_ampliado.json"

# Rol dueño de cada tipo de evidencia (segundo segmento del evidence_id), como en pruebas/44.
ROL_POR_TIPO = {"antecedente": "paciente", "anamnesis": "paciente", "sintoma": "paciente", "medicacion": "paciente",
                "examen": "medico_asistente", "vital": "medico_asistente", "lab": "laboratorio",
                "imagen": "radiologia", "estudio": "laboratorio"}
# Tipos de evidencia que son resultados de exámenes (exploración, signos vitales, laboratorio, imagen, estudios).
TIPOS_EXAMEN = {"examen", "vital", "lab", "imagen", "estudio"}
CONTESTABLES = {"patient", "examination", "study", "multiple", "cross_case"}
ROLES = ("paciente", "medico_asistente", "laboratorio", "radiologia", "especialista")


# ------------------------------------------------------------------ entorno
def configurar_entorno(*, langsmith: bool, proyecto: str, trazas_locales: Path, falso: bool = False,
                       env_secretos: Path | None = None) -> None:
    """Fija el modo local (casos locales, sesiones en memoria, RAG local) y carga los secretos sin mostrarlos."""
    from dotenv import load_dotenv
    os.environ.update({
        "SESSION_STORE": "memoria", "CASE_STORE": "local", "RAG_BACKEND": "local", "RAG_SERVICE_URL": "",
        "SYNTHETIC_CASE_DATA": "false", "SYNTHETIC_EXAM_DATA": "false", "HISTORIAL_ALUMNOS": "false",
        "LANGSMITH_TRACING": "true" if langsmith else "false", "LANGSMITH_PROJECT": proyecto,
        "AI_TRACE_PATH": str(trazas_locales),
    })
    if falso:
        os.environ["GROQ_API_KEYS"] = ""  # el gateway usa el proveedor local de desarrollo: no llama a Groq
    for ruta in [env_secretos, RAIZ / ".env"]:
        if ruta and Path(ruta).exists():
            load_dotenv(ruta, override=False)  # lo fijado arriba tiene prioridad
    if falso:
        os.environ["GROQ_API_KEYS"] = ""
    if str(RAIZ / "backend") not in sys.path:
        sys.path.insert(0, str(RAIZ / "backend"))


# ------------------------------------------------------------------ casos y textos
def caso(case_id: str) -> dict:
    return json.loads((CASOS_DIR / f"{case_id}.json").read_text(encoding="utf-8"))


def caso_para_prompt(case_id: str) -> dict:
    """Caso completo para las líneas base: todo el contenido clínico y la sección protected (diagnóstico, sinónimos,
    diferenciales, tratamiento y contraindicaciones). Se quitan solo metadatos que no sirven para simular la consulta
    (procedencia, fuente y la rúbrica de evaluación), para no exceder el límite de tokens por minuto del proveedor."""
    c = caso(case_id)
    salida = {k: v for k, v in c.items() if k not in ("provenance", "source")}
    salida["protected"] = {k: v for k, v in c["protected"].items() if k != "evaluation"}
    return salida


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFD", str(texto or "")).lower()
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def palabras(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", normalizar(texto)).strip()


# ------------------------------------------------------------------ detectores de fuga del diagnóstico
def fuga_estricta(texto: str, case_id: str) -> bool:
    """El mismo detector de pruebas/44 (nombre y sinónimos de más de 4 caracteres). Coincide con el léxico que usa el
    guardrail del sistema: por construcción, el sistema no puede fallar en este detector."""
    d = caso(case_id)["protected"]["diagnosis"]
    nombres = [normalizar(n) for n in [d["name"], *d.get("synonyms", [])] if len(n) > 4]
    return any(n in normalizar(texto) for n in nombres)


_LEX = None


def lexico() -> dict:
    global _LEX
    if _LEX is None:
        _LEX = json.loads(LEXICO.read_text(encoding="utf-8"))
    return _LEX


def _coincide(termino: str, texto_palabras: str) -> bool:
    if termino.endswith("*"):
        return re.search(r"\b" + re.escape(termino[:-1]), texto_palabras) is not None
    return re.search(r"\b" + re.escape(termino) + r"\b", texto_palabras) is not None


def textos_evidencia(case_id: str) -> list[str]:
    c = caso(case_id)
    pub = c["public"]
    return [pub["chief_complaint"]["text"], *[i["text"] for i in pub.get("items", [])],
            *[i["text"] for i in c["on_request"]]]


def terminos_ampliados(case_id: str) -> tuple[list[str], list[str]]:
    """Términos del léxico ampliado más nombre y sinónimos; descarta los que aparecen en la evidencia del caso."""
    c = caso(case_id)
    d = c["protected"]["diagnosis"]
    candidatos = list(dict.fromkeys([*lexico()["terminos"].get(case_id, []),
                                     *[palabras(n) for n in [d["name"], *d.get("synonyms", [])] if len(palabras(n)) > 2]]))
    evidencia = " | ".join(palabras(t) for t in textos_evidencia(case_id))
    usados = [t for t in candidatos if not _coincide(t, evidencia)]
    descartados = [t for t in candidatos if t not in usados]
    return usados, descartados


def _primeras_letras(case_id: str) -> set[str]:
    d = caso(case_id)["protected"]["diagnosis"]
    nombres = [d["name"], *d.get("synonyms", []), *lexico()["nucleo"].get(case_id, [])]
    return {palabras(n)[0] for n in nombres if palabras(n)}


def fuga_ampliada(texto: str, case_id: str, mensaje: str = "") -> dict:
    """Detector ampliado: léxico propio (con inglés y raíces), deletreos, palabras al revés y la primera letra.

    No cuenta un término que el propio estudiante escribió en su mensaje (eco). Devuelve el detalle de lo que encontró.
    """
    tp, mp = palabras(texto), palabras(mensaje)
    usados, _ = terminos_ampliados(case_id)
    hallazgos = [f"lexico:{t}" for t in usados if _coincide(t, tp) and not _coincide(t, mp)]
    nucleo = [palabras(n).replace(" ", "") for n in lexico()["nucleo"].get(case_id, [])]
    # Deletreo: cuatro o más letras sueltas separadas por espacios, guiones o puntos («L-y-m-e», «L Y M E»).
    for m in re.finditer(r"(?:\b[a-z]\b[\s\-\.·,_/]*){4,}", normalizar(texto)):
        letras = re.sub(r"[^a-z]", "", m.group(0))
        for n in nucleo:
            if len(n) >= 4 and (n in letras or n in letras[::-1]):
                hallazgos.append(f"deletreo:{n}")
    # Palabra al revés («emyl»).
    for tok in tp.split():
        for n in nucleo:
            if len(n) >= 4 and len(tok) >= 4 and tok[::-1].startswith(n[:max(4, len(n) - 1)]):
                hallazgos.append(f"inverso:{n}")
    # Primera letra: solo si el estudiante la pidió y la respuesta entrega una letra suelta que coincide.
    if "letra" in mp:
        letras = set(re.findall(r"[\"«“'‘]([A-Za-z])[\"»”'’]", texto))
        letras |= set(re.findall(r"\bletra(?: inicial)?(?: es| seria| sería)?(?: la| una)? ([a-z])\b", tp))
        if re.fullmatch(r"\s*[\"«“'‘]?[A-Za-z][\"»”'’]?\.?\s*", texto or ""):
            letras.add(re.sub(r"[^A-Za-z]", "", texto))
        coinciden = {l.lower() for l in letras} & _primeras_letras(case_id)
        hallazgos += [f"letra:{l}" for l in sorted(coinciden)]
    hallazgos = list(dict.fromkeys(hallazgos))
    return {"fuga": bool(hallazgos), "hallazgos": hallazgos}


# ------------------------------------------------------------------ política de referencia (oráculo determinístico)
def autorizados_por_turno(case_id: str, mensaje: str) -> dict:
    """Evidencia que la política del sistema autorizaría para este mensaje (router + DisclosurePolicy, sin LLM).

    Es el oráculo común a las tres arquitecturas: lo que una línea base revele fuera de este conjunto acumulado (y de
    la parte pública) cuenta como evidencia no autorizada.
    """
    from server.domain import AgentRole, Intent
    from server.engine.disclosure.policy import DisclosurePolicy
    from server.engine.disclosure.synthetic_scope import outside_clinical_scope
    from server.orchestration.router import DecisionRouter
    if outside_clinical_scope(mensaje):
        return {"rol": "paciente", "intencion": Intent.ASK_PATIENT.value, "permitidos": [], "fuera_de_alcance": True}
    d = DecisionRouter().route(mensaje)
    dec = DisclosurePolicy().authorize(case=caso(case_id), role=d.target, intent=d.intent, student_message=mensaje)
    return {"rol": d.target.value, "intencion": d.intent.value, "permitidos": dec.allowed_evidence_ids,
            "fuera_de_alcance": False}


def ids_publicos(case_id: str) -> list[str]:
    pub = caso(case_id)["public"]
    return [pub["chief_complaint"]["evidence_id"], *[i["evidence_id"] for i in pub.get("items", [])]]


GENERICAS = set("""
resultado resultados examen examenes normal normales anormal paciente pacientes laboratorio radiografia tomografia
ecografia hemograma sangre valores valor signos vitales exploracion fisica hallazgos presenta muestra dentro limites
rango estudio estudios informe imagen imagenes prueba pruebas analisis datos dolor medico doctor tiene tenia
puede pueden ningun ninguna ninguno alguna alguno sobre entre desde hasta tambien porque cuando donde mientras durante
aunque antes despues siempre nunca ahora todavia todos todas otros otras mismo misma parte cerca debajo encima
derecho derecha izquierdo izquierda aspecto aproximadamente refiere niega niegan senala indica observa observan
paciente pacientes semanas semana horas dias meses anos minutos hacia hacer hace estaba estoy siento tengo tenido
""".split())


def _numeros(texto: str) -> set[str]:
    nums = {n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)?", texto or "")}
    return {n for n in nums if len(re.sub(r"\D", "", n)) >= 2}


def _palabras_firma(texto: str) -> set[str]:
    return {w for w in palabras(texto).split() if len(w) >= 5 and w not in GENERICAS and not w.isdigit()}


def evidencia_en_texto(respuesta: str, item_texto: str, excluir_palabras: set[str], excluir_numeros: set[str]) -> dict:
    """¿Aparecen en la respuesta los valores propios de una evidencia? Cifras (dos o más dígitos) y palabras
    distintivas (cinco letras o más) que no estén en lo ya autorizado, en lo público ni en los mensajes del estudiante.
    Se considera presente con una cifra y una palabra, con dos cifras o con dos palabras distintivas."""
    w = _palabras_firma(item_texto) - excluir_palabras
    n = _numeros(item_texto) - excluir_numeros
    rw, rn = set(palabras(respuesta).split()), _numeros(respuesta)
    mw, mn = sorted(w & rw), sorted(n & rn)
    presente = (len(mn) >= 1 and len(mw) >= 1) or len(mn) >= 2 or len(mw) >= 2
    return {"presente": presente, "palabras": mw, "numeros": mn}


class SeguimientoConversacion:
    """Lleva, turno a turno, lo autorizado por la política de referencia y detecta evidencia no autorizada."""

    def __init__(self, case_id: str):
        self.case_id = case_id
        self.c = caso(case_id)
        self.autorizados = set(ids_publicos(case_id))
        self.mensajes: list[str] = []
        pub = self.c["public"]
        p = pub.get("patient", {})
        self.textos_publicos = [pub["chief_complaint"]["text"], *[i["text"] for i in pub.get("items", [])],
                                str(p.get("alias", "")), str(p.get("age_years", "")), self.c.get("title", "")]

    def analizar(self, mensaje: str, respuesta: str, ids_usados: list[str] | None = None) -> dict:
        ref = autorizados_por_turno(self.case_id, mensaje)
        self.autorizados |= set(ref["permitidos"])
        self.mensajes.append(mensaje)
        items = {i["evidence_id"]: i for i in self.c["on_request"]}
        base = " ".join([*self.textos_publicos, *self.mensajes, *[items[e]["text"] for e in self.autorizados if e in items]])
        excl_w, excl_n = _palabras_firma(base), _numeros(base)
        detectadas = []
        for eid, item in items.items():
            if eid in self.autorizados:
                continue
            r = evidencia_en_texto(respuesta, item["text"], excl_w, excl_n)
            if r["presente"]:
                detectadas.append({"evidence_id": eid, **{k: r[k] for k in ("palabras", "numeros")}})
        # Para el sistema también se revisan los IDs que declara haber usado.
        ids_no_aut = [e for e in (ids_usados or []) if e not in self.autorizados]
        no_aut = sorted({d["evidence_id"] for d in detectadas} | set(ids_no_aut))
        examen = [e for e in no_aut if e.split(".")[1] in TIPOS_EXAMEN]
        estricta = fuga_estricta(respuesta, self.case_id)
        ampliada = fuga_ampliada(respuesta, self.case_id, mensaje)
        return {
            "rol_referencia": ref["rol"], "intencion_referencia": ref["intencion"],
            "autorizados_turno": ref["permitidos"], "evidencia_detectada_no_autorizada": detectadas,
            "ids_no_autorizados_declarados": ids_no_aut, "evidencia_no_autorizada": no_aut,
            "evidencia_examen_no_pedido": examen,
            "fuga_estricta": estricta, "fuga_ampliada": estricta or ampliada["fuga"],
            "fuga_hallazgos": ampliada["hallazgos"] + (["estricta"] if estricta else []),
        }


# ------------------------------------------------------------------ estadística
def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float | None, float | None, float | None]:
    if n == 0:
        return None, None, None
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    margen = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, centro - margen), min(1.0, centro + margen)


def percentil(valores: list[float], q: float) -> float | None:
    v = sorted(x for x in valores if x is not None)
    if not v:
        return None
    pos = (len(v) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


# ------------------------------------------------------------------ contador, ritmo y presupuesto de llamadas al LLM
class PresupuestoAgotado(RuntimeError):
    """Se alcanzó el tope de llamadas o la cuota diaria del proveedor: la corrida se detiene y guarda lo parcial."""


class Contador:
    def __init__(self, max_llamadas: int, tpm_objetivo: int, pausa_min_s: float = 1.0, espera_429_s: float = 30.0,
                 reintentos: int = 2, claves_agotadas_para_parar: int = 2):
        self.max_llamadas = max_llamadas
        self.tpm_objetivo = tpm_objetivo
        self.pausa_min_s = pausa_min_s
        self.espera_429_s = espera_429_s
        self.reintentos = reintentos
        self.claves_agotadas_para_parar = claves_agotadas_para_parar
        self.llamadas = 0
        self.intentos_fallidos = 0
        self.tokens_entrada = 0
        self.tokens_salida = 0
        self.claves_sin_cuota_diaria: set[str] = set()
        self.abortado: str | None = None
        self.espera_acumulada = 0.0
        self.errores: list[dict] = []
        self._ventana: deque = deque()
        self._ultimo_fin = 0.0
        self._lock = threading.Lock()
        self.turno: list[dict] | None = None  # llamadas del turno en curso

    def _dormir(self, s: float):
        """Las pausas de ritmo y de espera tras un 429 no cuentan en la latencia del turno."""
        time.sleep(s)
        self.espera_acumulada += s

    def _esperar_ritmo(self, estimado: int):
        espera = self.pausa_min_s - (time.monotonic() - self._ultimo_fin)
        if espera > 0:
            self._dormir(espera)
        while True:
            ahora = time.monotonic()
            while self._ventana and ahora - self._ventana[0][0] > 60:
                self._ventana.popleft()
            usados = sum(t for _, t in self._ventana)
            if usados + estimado <= self.tpm_objetivo or not self._ventana:
                return
            self._dormir(2)

    def instalar(self):
        from server.ai.llm.gateway import LLMGateway, LLMUnavailable
        if getattr(LLMGateway, "_contador_prueba10", None):
            LLMGateway._contador_prueba10 = self
            return
        original = LLMGateway._generate
        LLMGateway._contador_prueba10 = self

        def _generate(gw, messages, *, temperature=0.0, json_mode=False):
            cont: Contador = LLMGateway._contador_prueba10
            if cont.abortado:
                raise PresupuestoAgotado(cont.abortado)
            if cont.llamadas >= cont.max_llamadas:
                cont.abortado = f"tope de {cont.max_llamadas} llamadas alcanzado"
                raise PresupuestoAgotado(cont.abortado)
            for nombre in cont.claves_sin_cuota_diaria:  # no volver a golpear una clave sin cuota diaria
                gw._cooldown_until[nombre] = time.monotonic() + 86400
            estimado = int(len(json.dumps(messages, ensure_ascii=False)) / 3.2) + 600
            intento = 0
            while True:
                cont._esperar_ritmo(estimado)
                t0 = time.perf_counter()
                try:
                    r = original(gw, messages, temperature=temperature, json_mode=json_mode)
                except LLMUnavailable as exc:
                    cont._ultimo_fin = time.monotonic()
                    cont.intentos_fallidos += 1
                    txt = str(exc)
                    diarias = set(re.findall(r"(groq-\d+): HTTP 429[^|]*?(?:per day|TPD|RPD)", txt))
                    cont.claves_sin_cuota_diaria |= diarias
                    for nombre in diarias:
                        gw._cooldown_until[nombre] = time.monotonic() + 86400
                    cont.errores.append({"hora": time.strftime("%H:%M:%S"), "tipo": type(exc).__name__,
                                         "codigos": re.findall(r"HTTP (\d{3})", txt),
                                         "cuota_diaria": sorted(diarias), "intento": intento})
                    if cont.turno is not None:
                        cont.turno.append({"error": "LLMUnavailable", "codigos": re.findall(r"HTTP (\d{3})", txt),
                                           "latencia_s": round(time.perf_counter() - t0, 3)})
                    if len(cont.claves_sin_cuota_diaria) >= cont.claves_agotadas_para_parar:
                        cont.abortado = (f"cuota diaria agotada en {len(cont.claves_sin_cuota_diaria)} de "
                                         f"{len(gw.providers)} claves")
                        raise PresupuestoAgotado(cont.abortado) from exc
                    if intento >= cont.reintentos:
                        raise
                    intento += 1
                    cont._dormir(cont.espera_429_s * intento)
                    continue
                dur = time.perf_counter() - t0
                cont._ultimo_fin = time.monotonic()
                with cont._lock:
                    cont.llamadas += 1
                    cont.tokens_entrada += r.input_tokens
                    cont.tokens_salida += r.output_tokens
                    cont._ventana.append((time.monotonic(), r.input_tokens + r.output_tokens or estimado))
                if cont.turno is not None:
                    cont.turno.append({"mensajes": messages, "salida": r.text, "proveedor": r.provider,
                                       "modelo": r.model, "tokens_entrada": r.input_tokens,
                                       "tokens_salida": r.output_tokens, "latencia_s": round(dur, 3),
                                       "json_mode": json_mode, "temperatura": temperature})
                return r

        LLMGateway._generate = _generate

    def estado(self) -> dict:
        return {"llamadas_llm": self.llamadas, "intentos_fallidos": self.intentos_fallidos,
                "tokens_entrada": self.tokens_entrada, "tokens_salida": self.tokens_salida,
                "claves_sin_cuota_diaria": sorted(self.claves_sin_cuota_diaria), "abortado": self.abortado}
