"""Soporte común de las pruebas con Selenium (funcionales del Excel y E2E).

Arranca el backend local (uvicorn) con el perfil de pruebas, crea y borra cuentas temporales de Supabase Auth,
abre Chrome con Selenium e inyecta los guiones de prueba (micrófono simulado, registro de peticiones y fallos
provocados), y registra cada paso con su evidencia.

Ningún secreto del .env se imprime ni se escribe: los valores solo viven en la memoria de este proceso y en el
entorno del servidor. Al final, `limpiar_secretos` revisa la carpeta de resultados por si alguno se hubiera colado.
"""
from __future__ import annotations

import base64
import csv
import json
import os
import platform
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import requests
from dotenv import dotenv_values
from selenium import webdriver
from selenium.common.exceptions import JavascriptException, WebDriverException
from selenium.webdriver.common.by import By

# codigo/ -> carpeta de la ejecución -> batería -> pruebas_validacion_final -> raíz del repositorio
RAIZ = Path(__file__).resolve().parents[4]
EJECUTOR = "Rodrigo Nicolás Flores Álvarez"

# ---------------------------------------------------------------------------------------------------------------
# Consola: todo lo que se imprime queda también en consola.txt
# ---------------------------------------------------------------------------------------------------------------
_consola = None


def abrir_consola(ruta: Path) -> None:
    global _consola
    ruta.parent.mkdir(parents=True, exist_ok=True)
    _consola = open(ruta, "a", encoding="utf-8")


def log(*partes) -> None:
    texto = " ".join(str(p) for p in partes)
    linea = f"[{datetime.now().strftime('%H:%M:%S')}] {texto}"
    try:
        print(linea, flush=True)
    except UnicodeEncodeError:
        print(linea.encode("ascii", "replace").decode(), flush=True)
    if _consola:
        _consola.write(linea + "\n")
        _consola.flush()


# ---------------------------------------------------------------------------------------------------------------
# Entorno y servidor local
# ---------------------------------------------------------------------------------------------------------------
CLAVES_SECRETAS = ("GROQ_API_KEYS", "GROQ_API_KEY", "SUPABASE_SECRET_KEY", "SUPABASE_PUBLISHABLE_KEY",
                   "LANGSMITH_API_KEY", "RAG_HTTP_TOKEN", "TA011_VERCEL_BYPASS")


def leer_env(ruta: Path) -> dict[str, str]:
    if not ruta.exists():
        raise SystemExit(f"No existe el archivo de entorno {ruta}. Copia .env.example como .env y complétalo.")
    return {k: (v or "").strip() for k, v in dotenv_values(ruta).items() if k}


def valores_secretos(env: dict[str, str]) -> list[str]:
    valores = []
    for clave in CLAVES_SECRETAS:
        for parte in re.split(r"[,;\n]", env.get(clave, "") or ""):
            parte = parte.strip()
            if len(parte) >= 8:
                valores.append(parte)
    return valores


# Perfil local acordado: catálogo local, sesiones en memoria, RAG local, sin LangSmith. Supabase solo para Auth,
# el historial de los alumnos temporales («Mis simulaciones») y el Panel Doctor; Groq para el modelo.
PERFIL_LOCAL = {
    "CASE_STORE": "local",
    "SESSION_STORE": "memoria",
    "RAG_BACKEND": "local",
    "RAG_EMBEDDED": "false",
    "RAG_SERVICE_URL": "",
    "LANGSMITH_TRACING": "false",
    "LANGSMITH_TRACING_V2": "false",
    "LANGCHAIN_TRACING": "false",
    "LANGCHAIN_TRACING_V2": "false",
    "HISTORIAL_ALUMNOS": "true",
    "TTS_PROVIDER": "edge",
}
# Las actividades de grupo (HU-014) exigen sesiones persistentes en Supabase (api/groups.py: start_activity).
# Este segundo servidor local solo atiende esos recorridos; las sesiones que crea se borran al terminar.
PERFIL_GRUPOS = {**PERFIL_LOCAL, "SESSION_STORE": "supabase"}


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Servidor:
    def __init__(self, nombre: str, env: dict[str, str], perfil: dict[str, str], log_ruta: Path,
                 extra: dict[str, str] | None = None):
        self.nombre, self.env_base, self.perfil = nombre, env, {**perfil, **(extra or {})}
        # Ensayo sin el modelo real (PRUEBAS_SIN_GROQ=1): el backend usa su proveedor local de desarrollo.
        if os.environ.get("PRUEBAS_SIN_GROQ") == "1":
            self.perfil.update({"GROQ_API_KEYS": "", "GROQ_API_KEY": ""})
        self.log_ruta, self.proc, self.puerto = log_ruta, None, None

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.puerto}"

    def iniciar(self, timeout: float = 120) -> "Servidor":
        self.puerto = puerto_libre()
        env = {k: v for k, v in os.environ.items()}
        env.update(self.env_base)
        env.update(self.perfil)
        env.update({"PORT": str(self.puerto), "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"})
        self.log_ruta.parent.mkdir(parents=True, exist_ok=True)
        self._log = open(self.log_ruta, "a", encoding="utf-8")
        self._log.write(f"--- {datetime.now().isoformat(timespec='seconds')} servidor {self.nombre} en {self.url}\n")
        self._log.flush()
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "server.main:app", "--host", "127.0.0.1", "--port", str(self.puerto)],
            cwd=RAIZ / "backend", env=env, stdout=self._log, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        limite = time.time() + timeout
        while time.time() < limite:
            if self.proc.poll() is not None:
                raise RuntimeError(f"El servidor {self.nombre} terminó con código {self.proc.returncode}; ver {self.log_ruta}")
            try:
                if requests.get(self.url + "/api/status", timeout=2).ok:
                    log(f"Servidor {self.nombre} listo en {self.url}")
                    return self
            except requests.RequestException:
                pass
            time.sleep(0.5)
        raise RuntimeError(f"El servidor {self.nombre} no respondió en {timeout} s")

    def detener(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if getattr(self, "_log", None):
            self._log.close()

    def descripcion(self) -> dict:
        """Configuración del servidor sin valores secretos: solo si cada clave está presente."""
        presentes = {k: bool(self.env_base.get(k)) for k in
                     ("SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SECRET_KEY", "GROQ_API_KEYS")}
        no_secretas = {k: self.env_base.get(k, "") for k in ("GROQ_MODEL", "SYNTHETIC_CASE_DATA", "AI_LLM_TEMPERATURE",
                                                              "AI_LLM_TIMEOUT_SECONDS")}
        n_claves = len([p for p in re.split(r"[,;\n]", self.env_base.get("GROQ_API_KEYS", "")) if p.strip()])
        return {"nombre": self.nombre, "url": self.url, "comando": "python -m uvicorn server.main:app (cwd backend/)",
                "perfil": self.perfil, "del_env": no_secretas, "claves_presentes": presentes,
                "claves_groq": n_claves}


def estado_ia(base: str) -> dict:
    try:
        d = requests.get(base + "/api/ai/status", timeout=10).json()
        return {k: d.get(k) for k in ("llm_mode", "case_store", "session_store", "retrieval_mode", "langsmith_enabled",
                                       "synthetic_exam_data", "synthetic_case_data")}
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}


# ---------------------------------------------------------------------------------------------------------------
# Cuota compartida de Groq: turnos secuenciales con al menos 1,2 s entre uno y otro
# ---------------------------------------------------------------------------------------------------------------
class Groq:
    turnos = 0
    http_503 = 0
    http_429 = 0
    _ultimo = 0.0

    @classmethod
    def antes(cls):
        espera = 1.2 - (time.time() - cls._ultimo)
        if espera > 0:
            time.sleep(espera)
        cls.turnos += 1

    @classmethod
    def despues(cls, status: int | None):
        cls._ultimo = time.time()
        if status == 503:
            cls.http_503 += 1
        if status == 429:
            cls.http_429 += 1


# ---------------------------------------------------------------------------------------------------------------
# Supabase Auth: cuentas temporales y limpieza
# ---------------------------------------------------------------------------------------------------------------
@dataclass
class Cuenta:
    id: str
    email: str
    password: str
    rol: str
    nombre: str
    _token: str | None = field(default=None, repr=False)


class Supabase:
    def __init__(self, env: dict[str, str]):
        self.url = env.get("SUPABASE_URL", "").rstrip("/")
        self._secreta = env.get("SUPABASE_SECRET_KEY", "")
        self._publica = env.get("SUPABASE_PUBLISHABLE_KEY", "")
        self.cuentas: list[Cuenta] = []
        self.sesiones: set[str] = set()

    @property
    def disponible(self) -> bool:
        return bool(self.url and self._secreta and self._publica)

    def _admin(self) -> dict:
        h = {"apikey": self._secreta, "Content-Type": "application/json"}
        if not self._secreta.startswith("sb_"):
            h["Authorization"] = f"Bearer {self._secreta}"
        return h

    def crear_cuenta(self, rol: str, nombre: str, apellidos: str = "Selenium") -> Cuenta:
        email = f"selenium-{secrets.token_hex(6)}@example.com"
        password = secrets.token_urlsafe(18)
        r = requests.post(f"{self.url}/auth/v1/admin/users", headers=self._admin(), timeout=30, json={
            "email": email, "password": password, "email_confirm": True, "app_metadata": {"rol": rol},
            "user_metadata": {"nombres": nombre, "apellidos": apellidos, "privacidad_version": "1",
                              "privacidad_aceptada_en": datetime.utcnow().isoformat() + "Z"}})
        if not r.ok:
            raise RuntimeError(f"No se pudo crear la cuenta temporal ({rol}): HTTP {r.status_code}")
        cuenta = Cuenta(r.json()["id"], email, password, rol, f"{nombre} {apellidos}")
        self.cuentas.append(cuenta)
        log(f"Cuenta temporal creada: rol {rol}, {email}")
        return cuenta

    def token(self, cuenta: Cuenta) -> str:
        if cuenta._token:
            # Un cierre de sesión en el navegador (signOut global) revoca los tokens anteriores: se verifica.
            v = requests.get(f"{self.url}/auth/v1/user", timeout=30,
                             headers={"apikey": self._publica, "Authorization": f"Bearer {cuenta._token}"})
            if v.ok:
                return cuenta._token
        r = requests.post(f"{self.url}/auth/v1/token?grant_type=password", timeout=30,
                          headers={"apikey": self._publica, "Content-Type": "application/json"},
                          json={"email": cuenta.email, "password": cuenta.password})
        if not r.ok:
            raise RuntimeError(f"No se pudo iniciar sesión con la cuenta temporal: HTTP {r.status_code}")
        cuenta._token = r.json()["access_token"]
        return cuenta._token

    def registrar_sesion(self, session_id: str | None) -> None:
        if session_id:
            self.sesiones.add(session_id)

    def limpiar(self) -> dict:
        hecho = {"cuentas_borradas": 0, "cuentas_creadas": len(self.cuentas), "sesiones_borradas": 0,
                 "sesiones_registradas": len(self.sesiones), "errores": []}
        if not self.disponible:
            return hecho
        for sid in sorted(self.sesiones):
            try:
                r = requests.delete(f"{self.url}/rest/v1/sma_sesiones?session_id=eq.{sid}",
                                    headers={**self._admin(), "Prefer": "return=representation"}, timeout=30)
                if r.ok:
                    if r.text.strip() not in ("", "[]"):
                        hecho["sesiones_borradas"] += 1
                else:
                    hecho["errores"].append(f"sesión {sid}: HTTP {r.status_code}")
            except requests.RequestException as exc:
                hecho["errores"].append(f"sesión {sid}: {exc.__class__.__name__}")
        for c in self.cuentas:
            try:
                r = requests.delete(f"{self.url}/auth/v1/admin/users/{c.id}", headers=self._admin(), timeout=30)
                if r.ok:
                    hecho["cuentas_borradas"] += 1
                    log(f"Cuenta temporal borrada: {c.email} (rol {c.rol})")
                else:
                    hecho["errores"].append(f"cuenta {c.email}: HTTP {r.status_code}")
            except requests.RequestException as exc:
                hecho["errores"].append(f"cuenta {c.email}: {exc.__class__.__name__}")
        # Comprobación: las cuentas ya no existen.
        restantes = 0
        for c in self.cuentas:
            try:
                r = requests.get(f"{self.url}/auth/v1/admin/users/{c.id}", headers=self._admin(), timeout=30)
                restantes += r.status_code == 200
            except requests.RequestException:
                pass
        hecho["cuentas_que_siguen_existiendo"] = restantes
        return hecho


# ---------------------------------------------------------------------------------------------------------------
# API del simulador (pasos del Excel que son llamadas HTTP)
# ---------------------------------------------------------------------------------------------------------------
class Api:
    def __init__(self, base: str, supa: Supabase | None = None):
        self.base, self.supa = base, supa

    @staticmethod
    def cab(token: str | None = None, cap: str | None = None) -> dict:
        h = {"Content-Type": "application/json"}
        if token:
            h["Authorization"] = f"Bearer {token}"
        if cap:
            h["X-Session-Token"] = cap
        return h

    def iniciar(self, case_id: str, token: str | None = None):
        r = requests.post(f"{self.base}/api/ai/sessions", headers=self.cab(token), json={"case_id": case_id}, timeout=60)
        d = r.json() if r.ok else {}
        if self.supa:
            self.supa.registrar_sesion(d.get("session_id"))
        return r, d

    def mensaje(self, sid: str, texto: str, token: str | None = None, cap: str | None = None):
        Groq.antes()
        t0 = time.perf_counter()
        r = requests.post(f"{self.base}/api/ai/sessions/{sid}/message", headers=self.cab(token, cap),
                          json={"message": texto}, timeout=180)
        ms = (time.perf_counter() - t0) * 1000
        Groq.despues(r.status_code)
        return r, (r.json() if r.headers.get("content-type", "").startswith("application/json") else {}), ms

    def cerrar(self, sid: str, diagnostico: str | None, token: str | None = None, cap: str | None = None,
               confirmado: bool = True, hipotesis: list | None = None):
        r = requests.post(f"{self.base}/api/ai/sessions/{sid}/finish", headers=self.cab(token, cap), timeout=60,
                          json={"diagnosis": diagnostico, "confirmado": confirmado, "hypotheses": hipotesis or []})
        return r, (r.json() if r.headers.get("content-type", "").startswith("application/json") else {})

    def get(self, ruta: str, token: str | None = None, cap: str | None = None, **kw):
        return requests.get(f"{self.base}{ruta}", headers=self.cab(token, cap), timeout=60, **kw)


def caso_curado(case_id: str) -> dict:
    return json.loads((RAIZ / "data" / "cases" / "curated" / f"{case_id}.json").read_text(encoding="utf-8"))


def ids_casos_curados() -> list[str]:
    return sorted(p.stem for p in (RAIZ / "data" / "cases" / "curated").glob("*.json"))


# ---------------------------------------------------------------------------------------------------------------
# Chrome con Selenium
# ---------------------------------------------------------------------------------------------------------------
# Se ejecuta antes que los guiones de cada página:
#  - micrófono simulado: cada clic «dicta» la siguiente frase de window.__preguntas (o de sessionStorage);
#  - registro de peticiones fetch del propio sitio (window.__red), sin cabeceras y sin cuerpos de Supabase ni /api/config;
#  - fallos provocados de fetch (window.__falloFetch) y de la voz neuronal (sessionStorage «voz-fallos»);
#  - registro de la voz (window.__voz): intentos de audio, audio que sonó y frases leídas por la voz del navegador;
#  - rótulo opcional del paso en curso (sessionStorage «rotulo-prueba»), solo para los videos E2E.
GUION_INICIAL = r"""
(() => {
  const leerCola = () => { try { return JSON.parse(sessionStorage.getItem('preguntas-prueba') || '[]'); } catch { return []; } };
  window.__preguntas = leerCola();
  const siguiente = () => {
    let t = window.__preguntas.shift();
    try { sessionStorage.setItem('preguntas-prueba', JSON.stringify(window.__preguntas)); } catch {}
    return t || '¿Algo más que quiera contarme?';
  };
  class FakeRecognition {
    constructor() { this.lang = 'es-ES'; this.continuous = false; this.interimResults = false; }
    start() {
      const transcript = siguiente();
      const result = { resultIndex: 0, results: [Object.assign([{ transcript }], { isFinal: true })] };
      setTimeout(() => this.onstart && this.onstart(), 50);
      setTimeout(() => this.onresult && this.onresult(result), 400);
      setTimeout(() => this.onend && this.onend(), 700);
    }
    stop() { setTimeout(() => this.onend && this.onend(), 50); }
    abort() { this.stop(); }
  }
  window.SpeechRecognition = FakeRecognition;
  window.webkitSpeechRecognition = FakeRecognition;

  window.__red = [];
  window.__falloFetch = [];
  const fetchOriginal = window.fetch.bind(window);
  window.fetch = async function (input, init) {
    const url = typeof input === 'string' ? input : (input && input.url) || String(input);
    const method = ((init && init.method) || (input && input.method) || 'GET').toUpperCase();
    const absoluta = new URL(url, location.href);
    const propia = absoluta.origin === location.origin;
    const entry = { url: propia ? absoluta.pathname + absoluta.search : absoluta.origin + absoluta.pathname,
                    method, status: null, body: null, t: Date.now(), ms: null };
    window.__red.push(entry);
    if (propia) {
      try {
        const h = (init && init.headers) || {};
        const leer = n => (typeof h.get === 'function' ? h.get(n) : (h[n] || h[n.toLowerCase()]));
        entry.conAuth = !!leer('Authorization');
        entry.conCapacidad = !!leer('X-Session-Token');
        if (init && typeof init.body === 'string') entry.req = init.body.slice(0, 5000);
      } catch {}
    }
    const t0 = performance.now();
    const regla = window.__falloFetch.find(r => r.veces > 0 && absoluta.pathname.includes(r.patron) && (!r.metodo || r.metodo === method));
    if (regla) {
      regla.veces -= 1;
      entry.status = regla.status; entry.provocado = true; entry.ms = 0;
      entry.body = JSON.stringify(regla.cuerpo || { detail: 'Fallo provocado por la prueba.' });
      return new Response(entry.body, { status: regla.status, headers: { 'Content-Type': 'application/json' } });
    }
    try {
      const r = await fetchOriginal(input, init);
      entry.status = r.status; entry.ms = Math.round(performance.now() - t0);
      if (propia && absoluta.pathname.startsWith('/api/') && !absoluta.pathname.startsWith('/api/voz') && absoluta.pathname !== '/api/config') {
        r.clone().text().then(tx => { entry.body = tx.slice(0, 300000); }).catch(() => { entry.body = ''; });
      } else { entry.body = ''; }
      return r;
    } catch (e) {
      entry.error = String(e); entry.ms = Math.round(performance.now() - t0); entry.body = '';
      throw e;
    }
  };

  // Voz neuronal: frases en orden de aparición, intentos, fallos provocados y audio que sonó.
  window.__voz = { frases: [], intentos: [], sonaron: [], navegador: [] };
  const reglasVoz = () => { try { return JSON.parse(sessionStorage.getItem('voz-fallos') || 'null'); } catch { return null; } };
  const reescribir = src => {
    try {
      const u = new URL(src, location.href);
      if (u.pathname !== '/api/voz') return src;
      const texto = u.searchParams.get('texto') || '';
      let indice = window.__voz.frases.indexOf(texto);
      if (indice < 0) { window.__voz.frases.push(texto); indice = window.__voz.frases.length - 1; }
      const previos = window.__voz.intentos.filter(i => i.frase === indice + 1).length;
      const reglas = reglasVoz();
      let falla = false;
      if (reglas) {
        if (reglas.todas) falla = true;
        if ((reglas.primerIntento || []).includes(indice + 1) && previos === 0) falla = true;
        if ((reglas.siempre || []).includes(indice + 1)) falla = true;
      }
      window.__voz.intentos.push({ frase: indice + 1, intento: previos + 1, falla, t: Date.now() });
      if (falla) { u.pathname = '/api/voz-fallo-provocado'; return u.toString(); }
      return src;
    } catch { return src; }
  };
  const desc = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'src');
  Object.defineProperty(HTMLMediaElement.prototype, 'src', {
    configurable: true, enumerable: desc.enumerable,
    get() { return desc.get.call(this); },
    set(v) { desc.set.call(this, reescribir(String(v))); },
  });
  const AudioOriginal = window.Audio;
  const alSonar = ev => {
    const el = ev.target;
    try {
      const u = new URL(el.currentSrc || el.src, location.href);
      if (u.pathname === '/api/voz') window.__voz.sonaron.push({ frase: window.__voz.frases.indexOf(u.searchParams.get('texto') || '') + 1, t: Date.now() });
    } catch {}
  };
  window.Audio = function (src) {
    const a = new AudioOriginal();
    a.addEventListener('playing', alSonar);
    if (src !== undefined) a.src = src;
    return a;
  };
  window.Audio.prototype = AudioOriginal.prototype;
  document.addEventListener('playing', alSonar, true);
  if (window.speechSynthesis) {
    const hablar = window.speechSynthesis.speak.bind(window.speechSynthesis);
    window.speechSynthesis.speak = u => { window.__voz.navegador.push({ texto: (u.text || '').slice(0, 80), voz: u.voice ? u.voice.name : null, t: Date.now() }); return hablar(u); };
  }

  // Rótulo del paso en curso (solo en los videos E2E).
  const ponerRotulo = () => {
    const texto = sessionStorage.getItem('rotulo-prueba');
    if (!texto || !document.body) return;
    let el = document.getElementById('rotulo-prueba-selenium');
    if (!el) {
      el = document.createElement('div');
      el.id = 'rotulo-prueba-selenium';
      el.setAttribute('aria-hidden', 'true');
      el.style.cssText = 'position:fixed;left:8px;bottom:8px;max-width:calc(100% - 16px);z-index:2147483647;' +
        'pointer-events:none;background:rgba(15,23,42,.86);color:#fff;font:600 13px/1.35 Segoe UI,Arial,sans-serif;' +
        'padding:6px 10px;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.3);box-sizing:border-box;white-space:normal';
      document.body.appendChild(el);
    }
    el.textContent = texto;
  };
  window.__ponerRotulo = ponerRotulo;
  document.addEventListener('DOMContentLoaded', ponerRotulo);
})();
"""


def nuevo_chrome(ancho: int = 1440, alto: int = 1000, movil: dict | None = None, x: int = 0, y: int = 0,
                 headless: bool = False, reducir_movimiento: bool = False) -> webdriver.Chrome:
    op = webdriver.ChromeOptions()
    for a in ("--autoplay-policy=no-user-gesture-required", "--mute-audio", "--lang=es-PE", "--no-first-run",
              "--no-default-browser-check", "--disable-search-engine-choice-screen",
              "--disable-features=PasswordLeakDetection,AutofillServerCommunication,Translate,CalculateNativeWinOcclusion",
              "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding",
              "--disable-background-timer-throttling",
              f"--window-size={ancho},{alto}", f"--window-position={x},{y}"):
        op.add_argument(a)
    # PRUEBAS_HEADLESS=1: Chrome sin ventana. Evita que otras ventanas del escritorio le quiten el foco y cierren
    # diálogos y menús a mitad de un paso; el video sale igual porque se graba con CDP (Page.startScreencast).
    if headless or os.environ.get("PRUEBAS_HEADLESS") == "1":
        op.add_argument("--headless=new")
    op.add_experimental_option("prefs", {"credentials_enable_service": False,
                                         "profile.password_manager_enabled": False,
                                         "intl.accept_languages": "es-PE,es"})
    op.add_experimental_option("excludeSwitches", ["enable-automation"])
    if movil:
        op.add_experimental_option("mobileEmulation", movil)
    op.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    driver = webdriver.Chrome(options=op)
    driver.set_page_load_timeout(60)
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": GUION_INICIAL})
    # La página se comporta como enfocada aunque otra ventana del escritorio tenga el foco (animaciones y menús).
    try:
        driver.execute_cdp_cmd("Emulation.setFocusEmulationEnabled", {"enabled": True})
    except Exception:  # noqa: BLE001
        pass
    if reducir_movimiento:
        driver.execute_cdp_cmd("Emulation.setEmulatedMedia",
                               {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]})
    return driver


def versiones_navegador(driver) -> dict:
    caps = driver.capabilities
    return {"navegador": caps.get("browserName"), "version_navegador": caps.get("browserVersion"),
            "chromedriver": (caps.get("chrome") or {}).get("chromedriverVersion", "").split(" ")[0],
            "selenium": __import__("selenium").__version__}


class Pagina:
    """Ayudas sobre un driver: esperas, clics, red registrada, capturas y errores de JavaScript."""

    def __init__(self, driver, base: str, capturas: Path, nombre: str = ""):
        self.d, self.base, self.capturas, self.nombre = driver, base, capturas, nombre
        self.errores_js: list[str] = []
        self.consola: list[str] = []

    # --- navegación y DOM ---
    def ir(self, ruta: str):
        self.d.get(self.base + ruta)
        self.esperar(lambda: self.js("return document.readyState") == "complete", 60)
        # Deja terminar las animaciones de entrada (opacidad 0 -> 1) antes de buscar elementos visibles.
        try:
            self.esperar(lambda: self.js(
                "return document.getAnimations().every(a => a.playState !== 'running' || "
                "a.effect.getComputedTiming().iterations === Infinity)"), 6)
        except TimeoutError:
            pass
        time.sleep(0.3)

    def clic_tolerante(self, css: str, timeout: float = 20):
        """Clic en un elemento que debería estar visible; si Selenium no lo ve visible (animación detenida), lo
        pulsa por JavaScript y lo deja anotado en la consola con su estilo calculado."""
        try:
            return self.clic(css, timeout)
        except TimeoutError:
            if not self.existe(css):
                raise
            info = self.js("const e=document.querySelector(arguments[0]); const s=getComputedStyle(e);"
                           "return `opacity=${s.opacity} display=${s.display} visibility=${s.visibility} "
                           "animaciones=${document.getAnimations().map(a=>a.playState).join(',')}`", css)
            log(f"{css} no figuraba visible para Selenium ({info}); se pulsa por JavaScript.")
            self.clic_js(css)
            return None

    def js(self, script: str, *args):
        return self.d.execute_script(script, *args)

    def q(self, css: str):
        return self.d.find_element(By.CSS_SELECTOR, css)

    def qs(self, css: str):
        return self.d.find_elements(By.CSS_SELECTOR, css)

    def existe(self, css: str) -> bool:
        return bool(self.qs(css))

    def visible(self, css: str) -> bool:
        return any(e.is_displayed() for e in self.qs(css))

    def texto(self, css: str) -> str:
        """Texto visible; si el elemento está oculto (por ejemplo, en otra pestaña), su textContent."""
        els = self.qs(css)
        if not els:
            return ""
        return els[0].text or (els[0].get_attribute("textContent") or "").strip()

    def texto_dom(self, css: str) -> str:
        return self.js("const e=document.querySelector(arguments[0]);return e?e.textContent:''", css) or ""

    def esperar(self, condicion, timeout: float = 30, intervalo: float = 0.25, mensaje: str = ""):
        limite = time.time() + timeout
        ultimo = None
        while time.time() < limite:
            try:
                v = condicion()
                if v:
                    return v
            except (WebDriverException, JavascriptException) as exc:
                ultimo = exc
            time.sleep(intervalo)
        raise TimeoutError(mensaje or f"tiempo de espera agotado ({timeout} s)" + (f": {ultimo.msg}" if ultimo else ""))

    def esperar_visible(self, css: str, timeout: float = 30):
        return self.esperar(lambda: next((e for e in self.qs(css) if e.is_displayed()), None), timeout,
                            mensaje=f"no apareció {css}")

    def clic(self, css: str, timeout: float = 30):
        el = self.esperar_visible(css, timeout)
        self.js("arguments[0].scrollIntoView({block:'center', behavior:'instant'})", el)
        time.sleep(0.15)
        try:
            el.click()
        except WebDriverException:
            self.js("arguments[0].click()", el)
        return el

    def clic_js(self, css: str):
        self.js("document.querySelector(arguments[0]).click()", css)

    def escribir(self, css: str, texto: str, limpiar: bool = True):
        el = self.esperar_visible(css)
        if limpiar:
            el.clear()
        el.send_keys(texto)
        return el

    def clic_boton_texto(self, texto: str, timeout: float = 30):
        xp = f"//button[normalize-space(.)='{texto}']"
        el = self.esperar(lambda: next((e for e in self.d.find_elements(By.XPATH, xp) if e.is_displayed()), None),
                          timeout, mensaje=f"no apareció el botón «{texto}»")
        self.js("arguments[0].scrollIntoView({block:'center', behavior:'instant'})", el)
        time.sleep(0.15)
        try:
            el.click()
        except WebDriverException:
            self.js("arguments[0].click()", el)
        return el

    # --- red registrada por el guion inicial ---
    def marca(self) -> int:
        return self.js("return (window.__red||[]).length") or 0

    def red(self, desde: int = 0) -> list[dict]:
        return self.js("return (window.__red||[]).slice(arguments[0])", desde) or []

    def esperar_respuesta(self, patron: str, desde: int = 0, timeout: float = 120, metodo: str | None = None,
                          con_cuerpo: bool = True) -> dict:
        def buscar():
            for e in self.red(desde):
                if patron in e["url"] and (not metodo or e["method"] == metodo) and e["status"] is not None:
                    if not con_cuerpo or e.get("body") is not None:
                        return e
            return None
        return self.esperar(buscar, timeout, mensaje=f"no llegó la respuesta de {patron}")

    @staticmethod
    def cuerpo(entry: dict) -> dict:
        try:
            return json.loads(entry.get("body") or "{}")
        except json.JSONDecodeError:
            return {}

    # --- evidencia ---
    def captura(self, nombre: str) -> str:
        self.capturas.mkdir(parents=True, exist_ok=True)
        ruta = self.capturas / f"{nombre}.png"
        try:
            self.d.save_screenshot(str(ruta))
            return str(ruta)
        except WebDriverException:
            return ""

    def leer_consola(self) -> None:
        try:
            for e in self.d.get_log("browser"):
                msg = e.get("message", "")
                self.consola.append(f"{e.get('level')} {msg}")
                if e.get("level") == "SEVERE" and "Uncaught" in msg:
                    self.errores_js.append(msg[:300])
        except WebDriverException:
            pass

    def rotulo(self, texto: str | None):
        try:
            if texto:
                self.js("sessionStorage.setItem('rotulo-prueba', arguments[0]); window.__ponerRotulo && window.__ponerRotulo();", texto)
            else:
                self.js("sessionStorage.removeItem('rotulo-prueba'); const e=document.getElementById('rotulo-prueba-selenium'); if(e) e.remove();")
        except WebDriverException:
            pass

    def http_503(self, desde: int = 0) -> int:
        return sum(1 for e in self.red(desde) if "/message" in e["url"] and e["status"] in (503, 429))


# ---------------------------------------------------------------------------------------------------------------
# Acciones del simulador por la interfaz
# ---------------------------------------------------------------------------------------------------------------
def saltar_voces(p: Pagina):
    for b in p.qs('[data-role="skip-speech"]'):
        try:
            if b.is_displayed():
                b.click()
        except WebDriverException:
            pass


def desde_portada(p: Pagina, especialidad: str, nombres=("Estudiante", "De Prueba")) -> str:
    p.ir("/index.html")
    p.clic_tolerante('[data-role="open-case-picker"]')
    p.esperar_visible('[data-role="case-picker"] [name="nombres"]')
    f = '[data-role="case-picker"]'
    p.escribir(f + ' [name="nombres"]', nombres[0])
    p.escribir(f + ' [name="apellidos"]', nombres[1])
    p.js("const r=document.querySelector(arguments[0]); r.click(); r.checked=true;",
         f'{f} input[name="especialidad"][value="{especialidad}"]')
    p.clic(f + ' button[type="submit"]')
    p.esperar(lambda: "simulacion.html?especialidad=" in p.d.current_url, 30)
    p.esperar(lambda: p.js("return document.readyState") == "complete", 30)
    return p.d.current_url


MIC_LISTO = ("const m=document.querySelector('button.mic-button');"
             "return !!m && !m.disabled && !m.classList.contains('hidden') && getComputedStyle(m).display!=='none'")


def iniciar_consulta(p: Pagina, timeout: float = 240, saltar: bool = True) -> dict:
    p.esperar(lambda: p.js("const b=document.querySelector('[data-role=\"start-simulation\"]');return b && !b.disabled"),
              60, mensaje="el botón de iniciar no se habilitó")
    m = p.marca()
    for _ in range(3):
        p.clic('[data-role="start-simulation"]')
        try:
            p.esperar(lambda: any(("/api/caso" in e["url"] or e["url"].endswith("/iniciar") or "/restore" in e["url"])
                                  for e in p.red(m)), 10)
            break
        except TimeoutError:
            log("El clic en «Iniciar» no pidió el caso; se repite el clic.")
    limite = time.time() + timeout
    while not p.js(MIC_LISTO):
        if time.time() > limite:
            raise TimeoutError("el doctor no terminó la presentación del caso")
        if saltar:
            saltar_voces(p)
        time.sleep(0.35)
    caso = {}
    for e in p.red(m):
        if "/api/caso" in e["url"] and e["status"] == 200:
            caso = Pagina.cuerpo(e)
        if "/actividades/" in e["url"] and e["url"].endswith("/iniciar") and e["status"] == 200:
            caso = Pagina.cuerpo(e).get("caso", {})
    sesion = next((Pagina.cuerpo(e) for e in p.red(m) if e["url"] == "/api/ai/sessions" and e["method"] == "POST"), {})
    return {"caso": caso, "paciente": p.texto('[data-role="record-name"]'), "sesion_id": sesion.get("session_id"),
            "marca": m}


def preguntar(p: Pagina, texto: str, leer: float = 1.5, timeout: float = 180) -> dict:
    """Dicta una pregunta con el micrófono simulado y espera la respuesta y el «Tu turno»."""
    antes = len(p.qs(".chat-row"))
    p.js("window.__preguntas = [arguments[0]]; sessionStorage.setItem('preguntas-prueba', JSON.stringify([arguments[0]]));", texto)
    m = p.marca()
    Groq.antes()
    t0 = time.perf_counter()
    p.esperar(lambda: p.js(MIC_LISTO), 60, mensaje="el micrófono no está disponible")
    p.clic('button.mic-button')
    e = p.esperar_respuesta("/message", m, timeout)
    ms = e.get("ms") or (time.perf_counter() - t0) * 1000
    Groq.despues(e["status"])
    cuerpo = Pagina.cuerpo(e)
    time.sleep(leer)
    limite = time.time() + timeout
    while p.texto_dom('[data-role="conversation-status"]').strip() != "Tu turno":
        if time.time() > limite:
            raise TimeoutError("la consulta no volvió a «Tu turno»")
        saltar_voces(p)
        time.sleep(0.4)
    despues = len(p.qs(".chat-row"))
    return {"status": e["status"], "agente": cuerpo.get("agent"), "respuesta": cuerpo.get("response", ""),
            "cuerpo": cuerpo, "nuevos": despues - antes, "ms": round(ms, 1)}


def diagnosticar(p: Pagina, texto: str, timeout: float = 120) -> dict:
    for _ in range(3):
        p.clic('[data-role="diagnosis-button"]')
        try:
            p.esperar_visible('[data-role="diagnosis-input"]', 4)
            break
        except TimeoutError:
            log("El panel de diagnóstico no se abrió; se repite el clic.")
    p.escribir('[data-role="diagnosis-input"]', texto)
    p.clic('[data-role="save-diagnosis"]')
    p.esperar_visible('[data-role="confirm-diagnosis"]')
    m = p.marca()
    p.clic('[data-role="confirm-diagnosis"]')
    e = p.esperar_respuesta("/finish", m, timeout)
    cuerpo = Pagina.cuerpo(e)
    if e["status"] == 200:
        p.esperar_visible('[data-role="evaluation-panel"]', 60)
    return {"status": e["status"], "cuerpo": cuerpo, "registro": cuerpo.get("registro"),
            "attempt": cuerpo.get("attempt"), "guardado_ui": p.texto('[data-role="evaluation-saved"]')}


def iniciar_sesion(p: Pagina, cuenta: Cuenta, timeout: float = 40) -> str:
    p.ir("/index.html")
    p.clic('[data-role="login"]')
    f = '[data-role="login-form"]'
    p.escribir(f + ' [name="correo"]', cuenta.email)
    p.escribir(f + ' [name="clave"]', cuenta.password)
    p.clic(f + ' button[type="submit"]')
    p.esperar(lambda: "docente.html" in p.d.current_url or p.visible('[data-role="auth-user"]'), timeout,
              mensaje="la sesión no se inició")
    time.sleep(1.0)
    if "docente.html" in p.d.current_url:
        return "redirigido al Panel Doctor"
    return "sesión iniciada: " + p.texto('[data-role="user-name"]')


def abrir_menu_perfil(p: Pagina, opcion: str):
    """Abre el menú del perfil y espera la opción; repite el clic si la página aún no había enganchado el menú."""
    p.esperar_visible('[data-role="profile-toggle"]')
    for _ in range(4):
        p.clic('[data-role="profile-toggle"]')
        try:
            return p.esperar_visible(opcion, 5)
        except TimeoutError:
            log("El menú del perfil no se abrió; se pulsa de nuevo.")
            time.sleep(1)
    return p.esperar_visible(opcion, 5)


def cerrar_sesion(p: Pagina):
    p.ir("/index.html")
    abrir_menu_perfil(p, '[data-role="logout"]')
    p.clic('[data-role="logout"]')
    p.esperar_visible('[data-role="auth-guest"]')


# ---------------------------------------------------------------------------------------------------------------
# Registro de pasos y resultados
# ---------------------------------------------------------------------------------------------------------------
class Bloqueado(Exception):
    """El paso no se puede ejecutar en este entorno; el mensaje explica por qué."""


class Observado(Exception):
    """El sistema funciona pero no cumple una meta de calidad o el resultado esperado quedó desactualizado."""


ESTADOS_PASO = ("PASA", "FALLA", "BLOQUEADO", "OBSERVADO")


class Registro:
    def __init__(self, carpeta: Path, nombre_json: str = "resultados.json"):
        self.carpeta = carpeta
        self.filas: list[dict] = []
        self.ruta_json = carpeta / nombre_json
        self.ruta_csv = carpeta / nombre_json.replace(".json", ".csv")
        self.meta: dict = {}

    def agregar(self, fila: dict):
        self.filas.append(fila)
        self.guardar()

    def guardar(self):
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.ruta_json.write_text(json.dumps({**self.meta, "pasos": self.filas}, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
        campos = list(dict.fromkeys(k for f in self.filas for k in f.keys()))
        with open(self.ruta_csv, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=campos)
            w.writeheader()
            for f in self.filas:
                w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                            for k, v in f.items()})


def ejecutar_paso(registro: Registro, clave: dict, descripcion: str, esperado: str, fn, pagina: Pagina | None = None,
                  datos: str = "", captura: str | None = None, previo_ok: bool = True, evidencia_dir: Path | None = None,
                  marca_tiempo: dict | None = None) -> dict:
    """Ejecuta un paso y lo registra. fn devuelve (ok, observado) o (estado, observado), o lanza Bloqueado/Observado."""
    fila = {**clave, "descripcion": descripcion, "datos": datos, "esperado": esperado, "observado": "",
            "resultado": "BLOQUEADO", "duracion_ms": 0, "captura": "", "evidencia": "",
            "inicio": datetime.now().isoformat(timespec="seconds")}
    t0 = time.perf_counter()
    marca = pagina.marca() if pagina else 0
    groq_503 = Groq.http_503 + Groq.http_429
    if marca_tiempo is not None:
        marca_tiempo["inicio"] = time.time()
    if not previo_ok:
        fila["observado"] = "No se ejecutó: falló o quedó bloqueado un paso previo del que depende."
    else:
        try:
            r = fn()
            estado, obs = r if isinstance(r, tuple) else (r, "")
            if estado not in ESTADOS_PASO:  # bool u otro valor verdadero/falso
                estado = "PASA" if estado else "FALLA"
            fila["resultado"], fila["observado"] = estado, (obs if isinstance(obs, str) else json.dumps(obs, ensure_ascii=False))
        except Bloqueado as exc:
            fila["resultado"], fila["observado"] = "BLOQUEADO", str(exc)
        except Observado as exc:
            fila["resultado"], fila["observado"] = "OBSERVADO", str(exc)
        except Exception as exc:  # noqa: BLE001
            fila["resultado"] = "FALLA"
            fila["observado"] = f"{exc.__class__.__name__}: {str(exc).splitlines()[0] if str(exc) else ''}"
        hubo_503 = (pagina.http_503(marca) if pagina else 0) or (Groq.http_503 + Groq.http_429 > groq_503)
        if fila["resultado"] == "FALLA" and hubo_503:
            fila["resultado"] = "BLOQUEADO"
            fila["observado"] = "Respuesta HTTP 503/429 del modelo (cuota de Groq). " + fila["observado"]
    fila["duracion_ms"] = round((time.perf_counter() - t0) * 1000)
    if marca_tiempo is not None:
        marca_tiempo["fin"] = time.time()
    if pagina and captura and fila["observado"] != "No se ejecutó: falló o quedó bloqueado un paso previo del que depende.":
        ruta = pagina.captura(captura)
        fila["captura"] = os.path.relpath(ruta, registro.carpeta) if ruta else ""
        pagina.leer_consola()
    registro.agregar(fila)
    etiqueta = " ".join(str(v) for v in clave.values())
    log(f"{fila['resultado']:<10} {etiqueta}  {descripcion}  ({fila['duracion_ms']} ms)  {fila['observado'][:160]}")
    return fila


def guardar_evidencia(carpeta: Path, nombre: str, datos) -> str:
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{nombre}.json"
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return ruta.name


# ---------------------------------------------------------------------------------------------------------------
# Máquina, commit y limpieza de secretos
# ---------------------------------------------------------------------------------------------------------------
def info_maquina() -> dict:
    info = {"sistema": f"{platform.system()} {platform.release()} ({platform.version()})",
            "python": platform.python_version()}
    try:
        info["sistema"] = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_OperatingSystem).Caption + ' ' + "
             "(Get-CimInstance Win32_OperatingSystem).Version"], capture_output=True, text=True, timeout=30
        ).stdout.strip() or info["sistema"]
        info["cpu"] = subprocess.run(["powershell", "-NoProfile", "-Command",
                                      "(Get-CimInstance Win32_Processor | Select-Object -First 1).Name"],
                                     capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:  # noqa: BLE001
        info["cpu"] = platform.processor()
    try:
        import psutil
        info["ram_gb"] = round(psutil.virtual_memory().total / 1024 ** 3, 1)
    except Exception:  # noqa: BLE001
        info["ram_gb"] = None
    info["equipo"] = platform.node()
    return info


def commit_actual() -> str:
    try:
        return subprocess.run(["git", "-C", str(RAIZ), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=20).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def estado_git() -> dict:
    """Commit y cambios sin confirmar del árbol de trabajo en el momento de la corrida (solo nombres de archivo)."""
    try:
        salida = subprocess.run(["git", "-C", str(RAIZ), "status", "--porcelain"], capture_output=True, text=True,
                                timeout=20).stdout.splitlines()
    except Exception:  # noqa: BLE001
        salida = []
    modificados = [l[3:] for l in salida if l[:2].strip() and not l.startswith("??")]
    return {"commit": commit_actual(), "archivos_versionados_modificados": modificados,
            "archivos_sin_seguimiento": len([l for l in salida if l.startswith("??")])}


def modulos_node(nombre: str) -> Path | None:
    """Carpeta de un paquete de Node: node_modules de la raíz o PRUEBAS_NODE_MODULES."""
    for base in (RAIZ / "node_modules", Path(os.environ.get("PRUEBAS_NODE_MODULES", "")) if os.environ.get("PRUEBAS_NODE_MODULES") else None):
        if base and (base / nombre).exists():
            return base / nombre
    return None


def limpiar_secretos(carpeta: Path, env: dict[str, str]) -> int:
    """Reemplaza cualquier valor secreto que aparezca en los archivos de texto de resultados. Devuelve cuántos."""
    valores = valores_secretos(env)
    cambios = 0
    for ruta in carpeta.rglob("*"):
        if ruta.suffix.lower() not in (".txt", ".json", ".csv", ".log", ".jsonl", ".md"):
            continue
        try:
            texto = ruta.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        nuevo = texto
        for v in valores:
            if v in nuevo:
                cambios += nuevo.count(v)
                nuevo = nuevo.replace(v, "[secreto omitido]")
        # Tokens JWT de Supabase que pudieran aparecer en registros.
        nuevo2 = re.sub(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", "[token omitido]", nuevo)
        if nuevo2 != nuevo:
            cambios += 1
            nuevo = nuevo2
        if nuevo != texto:
            ruta.write_text(nuevo, encoding="utf-8")
    return cambios
