"""Pruebas end to end (E2E) con Selenium y video, contra el backend local.

Reproduce los cuatro recorridos de la versión con Playwright (pruebas/47_e2e/e2e.cjs), con los mismos 28 pasos,
y endurece el criterio del paso R3.4 (caso E5.C2b): un alumno con sesión que cierra la consulta debe recibir
registro.guardado == true con su número de intento, no solo HTTP 200.

  R1  Invitado en escritorio: portada → especialidad → consulta → pregunta → examen → diagnóstico → hoja →
      «Probar otro caso» → «Cerrar simulador» → sin errores de JavaScript.
  R2  Invitado en celular (390 × 844): portada → consulta → pregunta → diagnóstico → hoja → sin desborde.
  R3  Alumno con cuenta: iniciar sesión → consulta → pregunta → diagnóstico registrado (guardado e intento) →
      hoja → cerrar sesión.
  R4  Doctor y alumno: el doctor crea un grupo, añade al alumno y asigna MED-008; el alumno lo resuelve desde
      «Mis grupos»; el doctor ve la entrega.

Cada recorrido se graba en video (screencast de Chrome, ver video.py). Las cuentas son temporales (Supabase Auth)
y se borran al terminar, junto con las sesiones que R4 deja en Supabase.

Uso, desde la raíz del repositorio (con backend/.venv):
  backend\\.venv\\Scripts\\python.exe pruebas_validacion_final\\09_e2e\\selenium_20261217\\codigo\\e2e_selenium.py
      [--env .env] [--salida <carpeta>] [--recorridos 1,2,3,4] [--sin-video]
"""
from __future__ import annotations

import argparse
import os
import json
import re
import secrets
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import soporte as s  # noqa: E402
import video as v  # noqa: E402

CARPETA = AQUI.parent
RECORRIDOS = {
    1: "Invitado en escritorio: de la portada al cierre del simulador",
    2: "Invitado en celular (390 × 844)",
    3: "Alumno con cuenta: iniciar sesión, consultar, cerrar y salir",
    4: "Doctor y alumno: grupo, actividad asignada, entrega y resultados",
}
MOVIL = {"deviceMetrics": {"width": 390, "height": 844, "pixelRatio": 3.0, "touch": True},
         "userAgent": ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
                       "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")}


class E2E:
    def __init__(self, args):
        self.args = args
        self.salida = Path(args.salida).resolve()
        self.capturas = self.salida / "capturas"
        self.videos = self.salida / "videos"
        self.registro = s.Registro(self.salida)
        self.env = s.leer_env(Path(args.env).resolve())
        self.supa = s.Supabase(self.env)
        self.grabadores: dict[int, list] = {}
        self.tramos: dict[int, list] = {}
        self.inicio_rec: dict[int, float] = {}
        self.fin_rec: dict[int, float] = {}
        self.navegador = {}
        self.servidores: dict[str, s.Servidor] = {}

    # --- pasos de un recorrido ---------------------------------------------------------------------------------
    def recorrido(self, n: int, pasos: list, pagina_de=None):
        s.log(f"== R{n}: {RECORRIDOS[n]}")
        ok_previo = True
        for i, (descripcion, esperado, fn, pagina) in enumerate(pasos, start=1):
            pagina = pagina() if callable(pagina) and not isinstance(pagina, s.Pagina) else pagina
            if pagina:
                pagina.rotulo(f"R{n}.{i} · {descripcion}")
            tiempo = {}
            fila = s.ejecutar_paso(self.registro, {"recorrido": f"R{n}", "paso": i, "id": f"R{n}.{i}"},
                                   descripcion, esperado, fn, pagina=pagina, captura=f"R{n}_paso{i:02d}",
                                   previo_ok=ok_previo, marca_tiempo=tiempo)
            if tiempo:
                self.tramos.setdefault(n, []).append((tiempo["inicio"], tiempo["fin"], pagina))
            ok_previo = ok_previo and fila["resultado"] == "PASA"
            time.sleep(0.8)  # pausa breve para que el video muestre el resultado de cada paso

    def chrome(self, n: int, base: str, nombre: str, **kw) -> s.Pagina:
        d = s.nuevo_chrome(**kw)
        if not self.navegador:
            self.navegador = s.versiones_navegador(d)
        p = s.Pagina(d, base, self.capturas, nombre)
        if not self.args.sin_video:
            g = v.GrabadorCDP(d, self.videos / "_cuadros" / f"R{n}_{nombre}").iniciar()
            self.grabadores.setdefault(n, []).append((p, g))
        return p

    def cerrar_chromes(self, n: int, paginas: list[s.Pagina]):
        self.fin_rec[n] = time.time()
        for p, g in self.grabadores.get(n, []):
            g.detener()
            if g.error:
                s.log(f"Aviso de video R{n} ({p.nombre}): {g.error}")
        for p in paginas:
            p.leer_consola()
            (self.salida / "consola_navegador").mkdir(parents=True, exist_ok=True)
            (self.salida / "consola_navegador" / f"R{n}_{p.nombre}.txt").write_text("\n".join(p.consola), encoding="utf-8")
            try:
                p.d.quit()
            except Exception:  # noqa: BLE001
                pass

    # --- recorridos ----------------------------------------------------------------------------------------------
    def r1(self):
        base = self.servidores["local"].url
        p = self.chrome(1, base, "invitado", ancho=1440, alto=1000)
        self.inicio_rec[1] = time.time()
        estado = {}

        def paso2():
            r = s.iniciar_consulta(p)
            estado["paciente1"] = r["paciente"]
            c = r["caso"]
            return bool(c.get("case_id")), f"{c.get('case_id')} {c.get('specialty')}; paciente {r['paciente']}"

        def pregunta(texto, agentes):
            def f():
                r = s.preguntar(p, texto)
                return (r["status"] == 200 and r["nuevos"] > 0 and r["agente"] in agentes,
                        f"HTTP {r['status']}, agente {r['agente']}, {r['nuevos']} mensajes nuevos, {r['ms']:.0f} ms")
            return f

        def paso5():
            r = s.diagnosticar(p, "Diagnóstico de la prueba end to end")
            estado["cierre"] = r["cuerpo"]
            reg = r["registro"] or {}
            ok = r["status"] == 200 and reg.get("guardado") is False and reg.get("motivo") == "invitado"
            return ok, f"HTTP {r['status']}, registro {json.dumps(reg, ensure_ascii=False)}; hoja: «{r['guardado_ui'][:90]}»"

        def paso6():
            propuesto = p.texto('[data-role="evaluation-student-diagnosis"]')
            puntaje = ((estado.get("cierre") or {}).get("evaluation") or {}).get("score")
            return (len(propuesto) > 3 and isinstance(puntaje, (int, float)),
                    f"puntaje del proceso {puntaje}; diagnóstico «{propuesto[:50]}»")

        def paso7():
            m = p.marca()
            p.clic('[data-role="another-case"]')
            e = p.esperar_respuesta("/api/caso", m, 60)
            c = s.Pagina.cuerpo(e)
            limite = time.time() + 240
            while not p.js(s.MIC_LISTO):
                if time.time() > limite:
                    raise TimeoutError("no apareció el micrófono")
                s.saltar_voces(p)
                time.sleep(0.35)
            paciente2 = p.texto('[data-role="record-name"]')
            return (c.get("specialty") == "cirugia_general" and paciente2 != estado["paciente1"],
                    f"{estado['paciente1']} → {paciente2} ({c.get('case_id')})")

        def paso8():
            r = s.diagnosticar(p, "Segundo diagnóstico de la prueba")
            if r["status"] != 200:
                return False, f"cierre del segundo caso: HTTP {r['status']}"
            p.clic('[data-role="close-simulator"]')
            p.esperar(lambda: "simulacion" not in p.d.current_url, 30)
            ruta = re.sub(r"^https?://[^/]+", "", p.d.current_url)
            return True, ruta

        def paso9():
            p.leer_consola()
            return len(p.errores_js) == 0, " | ".join(p.errores_js) or "0 errores de JavaScript sin capturar"

        self.recorrido(1, [
            ("Elegir especialidad en la portada (Cirugía general)", "Abre simulacion.html?especialidad=cirugia_general",
             lambda: (True, re.sub(r"^https?://[^/]+", "", s.desde_portada(p, "cirugia_general"))), p),
            ("Iniciar la simulación: el doctor presenta el caso", "Caso de cirugía general y ficha del paciente", paso2, p),
            ("Preguntar al paciente por voz", "HTTP 200; responde el paciente o el médico asistente",
             pregunta("¿Desde cuándo tiene la molestia?", ("paciente", "medico_asistente")), p),
            ("Pedir un examen de laboratorio", "HTTP 200; responde laboratorio o el médico asistente",
             pregunta("Solicito un hemograma completo", ("laboratorio", "medico_asistente")), p),
            ("Registrar el diagnóstico final con confirmación", "HTTP 200; registro {guardado: false, motivo: invitado}", paso5, p),
            ("Ver la hoja de evaluación con el puntaje del proceso", "Hoja con el diagnóstico propuesto y el puntaje", paso6, p),
            ("«Probar otro caso»: otro paciente de la misma especialidad", "Otro paciente de cirugía general", paso7, p),
            ("«Cerrar simulador» vuelve a la portada", "Tras cerrar la segunda consulta, vuelve a /index.html", paso8, p),
            ("Sin errores de JavaScript en todo el recorrido", "0 errores sin capturar en la consola", paso9, p),
        ])
        self.cerrar_chromes(1, [p])

    def r2(self):
        base = self.servidores["local"].url
        p = self.chrome(2, base, "celular", ancho=520, alto=1040, movil=MOVIL)
        self.inicio_rec[2] = time.time()
        estado = {}

        def paso2():
            r = s.iniciar_consulta(p)
            c = r["caso"]
            return bool(c.get("case_id")), f"{c.get('case_id')} {c.get('specialty')}; paciente {r['paciente']}"

        def paso3():
            r = s.preguntar(p, "¿Desde cuándo tiene la molestia?")
            return r["status"] == 200 and r["nuevos"] > 0, f"HTTP {r['status']}, agente {r['agente']}, {r['nuevos']} mensajes nuevos"

        def paso4():
            r = s.diagnosticar(p, "Diagnóstico de la prueba end to end")
            estado["cierre"] = r["cuerpo"]
            reg = r["registro"] or {}
            return (r["status"] == 200 and reg.get("guardado") is False,
                    f"HTTP {r['status']}, registro {json.dumps(reg, ensure_ascii=False)}")

        def paso5():
            propuesto = p.texto_dom('[data-role="evaluation-student-diagnosis"]').strip()
            puntaje = ((estado.get("cierre") or {}).get("evaluation") or {}).get("score")
            return (len(propuesto) > 3 and isinstance(puntaje, (int, float)),
                    f"puntaje del proceso {puntaje}; diagnóstico «{propuesto[:50]}»")

        def paso6():
            ancho = p.js("return document.documentElement.scrollWidth")
            vista = p.js("return window.innerWidth")
            return ancho <= 392, f"ancho del documento {ancho} px (ventana {vista} px)"

        self.recorrido(2, [
            ("Elegir especialidad en la portada (Pediatría)", "Abre simulacion.html?especialidad=pediatria",
             lambda: (True, re.sub(r"^https?://[^/]+", "", s.desde_portada(p, "pediatria"))), p),
            ("Iniciar la simulación en el celular", "Caso de pediatría y ficha del paciente", paso2, p),
            ("Preguntar al paciente", "HTTP 200 y respuesta en el chat", paso3, p),
            ("Registrar el diagnóstico final", "HTTP 200; registro de invitado sin guardar", paso4, p),
            ("Ver la hoja de evaluación", "Hoja con el diagnóstico propuesto y el puntaje", paso5, p),
            ("La página no se desborda a lo ancho", "scrollWidth ≤ 392 px", paso6, p),
        ])
        self.cerrar_chromes(2, [p])

    def r3(self):
        base = self.servidores["local"].url
        alumno = self.supa.crear_cuenta("alumno", "Alumno", "E2E Selenium")
        p = self.chrome(3, base, "alumno", ancho=1440, alto=1000)
        self.inicio_rec[3] = time.time()
        estado = {}

        def paso2():
            p.ir("/simulacion.html?especialidad=medicina_interna")
            r = s.iniciar_consulta(p)
            c = r["caso"]
            estado["sesion"] = r["sesion_id"]
            return bool(c.get("case_id")), f"{c.get('case_id')} {c.get('specialty')}; paciente {r['paciente']}"

        def paso3():
            r = s.preguntar(p, "¿Desde cuándo tiene la molestia?")
            return r["status"] == 200 and r["nuevos"] > 0, f"HTTP {r['status']}, agente {r['agente']}, {r['nuevos']} mensajes nuevos"

        def paso4():
            # Criterio reforzado (E5.C2b): con sesión iniciada el registro debe quedar guardado con número de intento.
            r = s.diagnosticar(p, "Diagnóstico del alumno E2E")
            estado["cierre"] = r["cuerpo"]
            reg = r["registro"] or {}
            intento = reg.get("numero_intento")
            ui = r["guardado_ui"]
            ok = (r["status"] == 200 and reg.get("guardado") is True and isinstance(intento, int) and intento >= 1
                  and f"intento {intento}" in ui)
            return ok, (f"HTTP {r['status']}, registro {json.dumps(reg, ensure_ascii=False)}; "
                        f"attempt {json.dumps(r['attempt'], ensure_ascii=False)}; hoja: «{ui[:120]}»")

        def paso5():
            propuesto = p.texto('[data-role="evaluation-student-diagnosis"]')
            puntaje = ((estado.get("cierre") or {}).get("evaluation") or {}).get("score")
            return (len(propuesto) > 3 and isinstance(puntaje, (int, float)),
                    f"puntaje del proceso {puntaje}; diagnóstico «{propuesto[:50]}»")

        def paso6():
            s.cerrar_sesion(p)
            return True, "la portada vuelve al modo invitado"

        self.recorrido(3, [
            ("Iniciar sesión desde la portada", "El menú muestra el nombre del alumno",
             lambda: (True, s.iniciar_sesion(p, alumno)), p),
            ("Abrir una consulta de Medicina interna con la sesión iniciada", "Caso de medicina interna", paso2, p),
            ("Preguntar al paciente", "HTTP 200 y respuesta en el chat", paso3, p),
            ("Registrar el diagnóstico final", "HTTP 200 y registro.guardado == true con número de intento ≥ 1; "
             "la hoja dice «Diagnóstico registrado: intento N»", paso4, p),
            ("Ver la hoja de evaluación", "Hoja con el diagnóstico propuesto y el puntaje", paso5, p),
            ("Cerrar sesión desde el menú del perfil", "La portada vuelve al modo invitado", paso6, p),
        ])
        self.cerrar_chromes(3, [p])

    def r4(self):
        base = self.servidores["grupos"].url
        doctor = self.supa.crear_cuenta("profesor", "Doctor", "E2E Selenium")
        alumno = self.supa.crear_cuenta("alumno", "Alumno", "E2E Selenium")
        pd = self.chrome(4, base, "doctor", ancho=1440, alto=1000)
        pa = self.chrome(4, base, "alumno", ancho=1440, alto=1000, x=40, y=40)
        self.inicio_rec[4] = time.time()
        nombre = f"Grupo E2E {secrets.token_hex(3)}"

        def paso2():
            for _ in range(3):
                try:
                    pd.ir("/docente.html?seccion=grupos")
                    break
                except Exception:  # noqa: BLE001
                    time.sleep(1.5)
            pd.esperar_visible("#create-group-form", 60)
            pd.escribir("#group-name", nombre)
            pd.escribir("#group-description", "Prueba end to end con Selenium; se elimina al terminar.")
            pd.clic_boton_texto("Crear grupo")
            pd.esperar_visible("#member-email", 60)
            return True, nombre

        def paso3():
            pd.escribir("#member-email", alumno.email)
            pd.clic_boton_texto("Añadir alumno")
            pd.esperar(lambda: any(alumno.email in e.text for e in pd.qs(".group-member")), 60)
            return True, alumno.email

        def paso4():
            pd.esperar(lambda: pd.js("const s=document.getElementById('assign-case'); return s && [...s.options].some(o=>o.value==='MED-008')"), 60)
            pd.js("const s=document.getElementById('assign-case'); s.value='MED-008'; s.dispatchEvent(new Event('change',{bubbles:true}))")
            pd.escribir("#assignment-title", "Actividad E2E")
            m = pd.marca()
            pd.clic_boton_texto("Asignar caso al grupo")
            e = pd.esperar_respuesta("/actividades", m, 60, metodo="POST")
            aid = (s.Pagina.cuerpo(e).get("actividades") or [{}])[0].get("id")
            return e["status"] == 201 and bool(aid), f"HTTP {e['status']}, actividad {aid}"

        def paso5():
            s.iniciar_sesion(pa, alumno)
            pa.ir("/grupos.html")
            pa.esperar(lambda: any(a.text.strip() == "Resolver caso" for a in pa.qs("#student-groups-list a")), 60)
            return nombre in pa.texto("#student-groups-list"), nombre

        def paso6():
            enlace = next(a for a in pa.qs("#student-groups-list a") if a.text.strip() == "Resolver caso")
            enlace.click()
            pa.esperar(lambda: "simulacion.html?actividad=" in pa.d.current_url, 30)
            r = s.iniciar_consulta(pa)
            for e in pa.red(r["marca"]):
                if e["url"].endswith("/iniciar") and e["status"] == 200:
                    self.supa.registrar_sesion((s.Pagina.cuerpo(e).get("session") or {}).get("session_id"))
            q = s.preguntar(pa, "¿Desde cuándo tiene la molestia?")
            if q["status"] != 200:
                return False, f"pregunta: HTTP {q['status']}"
            r2 = s.diagnosticar(pa, "Basalioma")
            return (r2["status"] == 200 and bool((r2["cuerpo"] or {}).get("report")),
                    f"caso {r['caso'].get('case_id')}; pregunta HTTP {q['status']} ({q['agente']}); cierre HTTP {r2['status']}, "
                    f"registro {json.dumps(r2['registro'], ensure_ascii=False)}; hoja: «{r2['guardado_ui'][:80]}»")

        def paso7():
            pd.clic("#refresh-groups")
            pd.esperar_visible("#group-results", 60)
            # El estado se lee en la fila del alumno (no en los rótulos de las tarjetas, que siempre dicen «Revisión pendiente»).
            def fila_alumno():
                return next((re.sub(r"\s+", " ", e.text) for e in pd.qs("#group-results tbody tr") if alumno.email in e.text), "")
            pd.esperar(lambda: re.search(r"Finalizada|Revisión pendiente", pd.texto("#group-results tbody .group-state") or ""), 60)
            fila = fila_alumno()
            entregas = pd.js("const c=[...document.querySelectorAll('#group-results .group-stat')].find(x=>x.textContent.includes('Entregas'));"
                             "return c ? c.querySelector('strong').textContent : ''")
            pd.js("document.getElementById('group-results').scrollIntoView({block:'center'})")
            ok = bool(re.search(r"Finalizada|Revisión pendiente", fila)) and entregas == "1/1"
            return ok, f"entregas {entregas}; fila del alumno: «{fila[:160]}»"

        self.recorrido(4, [
            ("El doctor inicia sesión", "Redirige al Panel Doctor", lambda: (True, s.iniciar_sesion(pd, doctor)), pd),
            ("El doctor crea un grupo en el Panel Doctor", "El grupo aparece y se puede gestionar", paso2, pd),
            ("El doctor añade al alumno registrado", "El correo del alumno aparece en el grupo", paso3, pd),
            ("El doctor asigna el caso MED-008 al grupo", "HTTP 201 con el id de la actividad", paso4, pd),
            ("El alumno inicia sesión y ve la actividad en «Mis grupos»", "La actividad aparece con «Resolver caso»", paso5, pa),
            ("El alumno resuelve el caso asignado", "Consulta, pregunta y cierre con reporte (HTTP 200)", paso6, pa),
            ("El doctor ve la entrega en los resultados del grupo", "Fila del alumno «Finalizada» o «Revisión pendiente» y Entregas 1/1", paso7, pd),
        ])
        pd.captura("R4_panel_doctor_final")
        self.cerrar_chromes(4, [pd, pa])

    # --- videos --------------------------------------------------------------------------------------------------
    def armar_videos(self, base_urls: dict[int, str]) -> list[dict]:
        hoy = datetime.now().strftime("%d/%m/%Y")
        partes, info = [], []
        for n in sorted(self.grabadores):
            grab = self.grabadores[n]
            mp4 = self.videos / f"R{n}_{['', 'invitado_escritorio', 'invitado_celular', 'alumno', 'doctor_y_alumno'][n]}.mp4"
            if n == 4:
                por_pagina = {id(p): g.cuadros for p, g in grab}
                tramos, prev_fin = [], self.inicio_rec[n]
                for ini, fin, pag in self.tramos.get(n, []):
                    tramos.append((prev_fin, fin, por_pagina.get(id(pag), [])))
                    prev_fin = fin
                tramos.append((prev_fin, self.fin_rec[n], por_pagina.get(id(grab[0][0]), [])))
                v.armar_video_tramos(tramos, mp4)
            else:
                v.armar_video(grab[0][1].cuadros, self.inicio_rec[n], self.fin_rec[n], mp4)
            pasos = [f for f in self.registro.filas if f["recorrido"] == f"R{n}"]
            aprobados = sum(f["resultado"] == "PASA" for f in pasos)
            png = v.portada([
                (f"Recorrido R{n}", 64, True, (255, 255, 255)),
                (RECORRIDOS[n], 40, False, (203, 213, 225)),
                (f"Prueba E2E con Selenium · {hoy}", 34, False, (148, 163, 184)),
                (f"Backend local: {base_urls[n]}", 34, False, (148, 163, 184)),
                *([("Modelo: proveedor local de desarrollo (cuota diaria de Groq agotada)", 30, False, (250, 204, 21))]
                  if os.environ.get("PRUEBAS_SIN_GROQ") == "1" else []),
                (f"Resultado: {aprobados}/{len(pasos)} pasos aprobados", 36, True, (134, 239, 172) if aprobados == len(pasos) else (252, 165, 165)),
            ], self.videos / f"_portada_R{n}.png")
            portada = v.video_portada(png, 4, self.videos / f"_portada_R{n}.mp4")
            partes += [portada, mp4]
            info.append({"recorrido": f"R{n}", **v.info_video(mp4)})
            s.log(f"Video R{n}: {mp4.name} ({info[-1]['duracion_s']} s, {info[-1]['tamano_mb']} MB)")
        if partes:
            total = v.concatenar(partes, self.videos / "E2E_completo_20261217.mp4")
            info.append({"recorrido": "R1–R4 con portadas", **v.info_video(total)})
            s.log(f"Video completo: {total.name} ({info[-1]['duracion_s']} s, {info[-1]['tamano_mb']} MB)")
        for f in self.videos.glob("_portada_R*"):
            f.unlink(missing_ok=True)
        v.borrar_cuadros(self.videos / "_cuadros")
        return info

    # --- ejecución -----------------------------------------------------------------------------------------------
    def ejecutar(self):
        self.salida.mkdir(parents=True, exist_ok=True)
        s.abrir_consola(self.salida / "consola.txt")
        inicio = datetime.now()
        solo = [int(x) for x in self.args.recorridos.split(",") if x.strip()]
        s.log(f"E2E con Selenium · inicio {inicio.isoformat(timespec='seconds')} · recorridos {solo}")
        if not self.supa.disponible and any(n in (3, 4) for n in solo):
            s.log("Aviso: faltan las claves de Supabase; R3 y R4 no podrán ejecutarse.")
        limpieza, videos = {}, []
        try:
            self.servidores["local"] = s.Servidor("local", self.env, s.PERFIL_LOCAL, self.salida / "servidor_local.log").iniciar()
            if 4 in solo:
                self.servidores["grupos"] = s.Servidor("grupos", self.env, s.PERFIL_GRUPOS,
                                                       self.salida / "servidor_grupos.log").iniciar()
            for n, fn in ((1, self.r1), (2, self.r2), (3, self.r3), (4, self.r4)):
                if n not in solo:
                    continue
                try:
                    fn()
                except Exception as exc:  # noqa: BLE001
                    s.log(f"El recorrido R{n} se interrumpió: {exc.__class__.__name__}: {exc}")
                    s.log(traceback.format_exc())
                    self.registro.agregar({"recorrido": f"R{n}", "paso": 0, "id": f"R{n}.0",
                                           "descripcion": "Preparar el recorrido", "resultado": "FALLA",
                                           "observado": f"{exc.__class__.__name__}: {exc}"})
                    self.fin_rec.setdefault(n, time.time())
                    for p, g in self.grabadores.get(n, []):
                        g.detener()
                        try:
                            p.d.quit()
                        except Exception:  # noqa: BLE001
                            pass
        finally:
            ia = {k: s.estado_ia(sv.url) for k, sv in self.servidores.items() if sv.proc}
            for sv in self.servidores.values():
                sv.detener()
            limpieza = self.supa.limpiar()
            s.log(f"Limpieza de Supabase: {limpieza['cuentas_borradas']}/{limpieza['cuentas_creadas']} cuentas temporales "
                  f"borradas, {limpieza['sesiones_borradas']} sesiones borradas de {limpieza['sesiones_registradas']} "
                  f"registradas (las del servidor local en memoria no existen en Supabase); cuentas que siguen existiendo: "
                  f"{limpieza.get('cuentas_que_siguen_existiendo')}; errores: {limpieza['errores'] or 'ninguno'}")
        if not self.args.sin_video:
            try:
                urls = {n: (self.servidores["grupos"].url if n == 4 else self.servidores["local"].url) for n in self.grabadores}
                videos = self.armar_videos(urls)
            except Exception as exc:  # noqa: BLE001
                s.log(f"No se pudieron armar los videos: {exc}")
                s.log(traceback.format_exc())
        fin = datetime.now()
        cuenta = {r: sum(f["resultado"] == r for f in self.registro.filas) for r in s.ESTADOS_PASO}
        ejecucion = {
            "prueba": "E2E con Selenium (recorridos R1–R4)",
            "inicio": inicio.isoformat(timespec="seconds"), "fin": fin.isoformat(timespec="seconds"),
            "duracion_min": round((fin - inicio).total_seconds() / 60, 1),
            "ejecutado_por": s.EJECUTOR, "maquina": s.info_maquina(), "commit": s.commit_actual(), "git": s.estado_git(),
            "comando": "backend\\.venv\\Scripts\\python.exe pruebas_validacion_final\\09_e2e\\selenium_20261217\\codigo\\e2e_selenium.py "
                       + " ".join(sys.argv[1:]),
            "navegador": self.navegador, "servidores": {k: sv.descripcion() for k, sv in self.servidores.items()},
            "estado_ia": ia, "groq": {"turnos": s.Groq.turnos, "http_503": s.Groq.http_503, "http_429": s.Groq.http_429},
            "modelo_real": os.environ.get("PRUEBAS_SIN_GROQ") != "1",
            "motivo_sin_modelo": os.environ.get("PRUEBAS_MOTIVO_SIN_GROQ") if os.environ.get("PRUEBAS_SIN_GROQ") == "1" else None,
            "resumen": {**cuenta, "total": len(self.registro.filas)}, "limpieza_supabase": limpieza, "videos": videos,
        }
        (self.salida / "ejecucion.json").write_text(json.dumps(ejecucion, ensure_ascii=False, indent=2), encoding="utf-8")
        self.registro.meta = {"prueba": ejecucion["prueba"], "inicio": ejecucion["inicio"], "fin": ejecucion["fin"],
                              "recorridos": RECORRIDOS, "resumen": ejecucion["resumen"]}
        self.registro.guardar()
        s.log(f"Pasos: {cuenta['PASA']} pasan, {cuenta['FALLA']} fallan, {cuenta['BLOQUEADO']} bloqueados de "
              f"{len(self.registro.filas)}. Turnos del modelo: {s.Groq.turnos}.")
        n = s.limpiar_secretos(self.salida, self.env)
        s.log(f"Revisión de secretos en los resultados: {n} reemplazos.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--env", default=str(s.RAIZ / ".env"))
    ap.add_argument("--salida", default=str(CARPETA / "resultados"))
    ap.add_argument("--recorridos", default="1,2,3,4")
    ap.add_argument("--sin-video", action="store_true")
    E2E(ap.parse_args()).ejecutar()


if __name__ == "__main__":
    main()
