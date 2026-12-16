"""Genera el registro de defectos y horas a partir de git y de la lista curada.

Uso (desde cualquier carpeta del repositorio):

    python pruebas_validacion_final/registro_defectos/generar_registro.py

Entradas:
- defectos_curados.json (junto a este script): campos que solo puede decidir una persona (título, descripción,
  severidad, estado, evidencia, fecha de detección y hashes de los commits).
- git: fecha, autor y asunto de cada commit citado, y la lista de commits cuyo mensaje sugiere una corrección.

Salidas (junto a este script): registro_defectos.xlsx (hojas Defectos, Resumen, Fuentes y método y Commits
revisados), registro_defectos.csv y README.md.

Requiere openpyxl. No lee .env ni ningún secreto.
"""
from __future__ import annotations

import csv
import json
import re
import statistics
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[1]
LIMA = timezone(timedelta(hours=-5))

# Autores de git -> integrante del equipo (un mismo integrante usó dos nombres de autor).
INTEGRANTES = {
    "JamesGuti3rrez": "James Bryam Gutiérrez Rubio (PM)",
    "James Gutierrez": "James Bryam Gutiérrez Rubio (PM)",
    "rodrigoflores2411": "Rodrigo Nicolás Flores Álvarez (Scrum Master)",
    "Rodrigo Flores": "Rodrigo Nicolás Flores Álvarez (Scrum Master)",
    "Cedamanos1": "Julio Eduardo Cedamanos Guevara (Developer)",
}

# Palabras del mensaje de commit que sugieren la corrección de un defecto.
PATRON_COMMITS = (r"corrig|correcc|arregl|\bfix|error|defect|\bbug|falla|fallo|alergi|evita|"
                  r"no se pierde|rechazad|desactualizad|inventad")

SEVERIDADES = ["crítica", "alta", "media", "baja"]
ESTADOS = ["corregido", "abierto", "aceptado como limitación"]

COLUMNAS = [
    ("ID", 10),
    ("Título", 42),
    ("Descripción", 70),
    ("Detección (cómo y dónde)", 40),
    ("Evidencia", 55),
    ("Fecha de detección", 17),
    ("Severidad", 11),
    ("Razón de la severidad", 45),
    ("Módulo", 28),
    ("Estado", 15),
    ("Commit de corrección", 12),
    ("Fecha de corrección", 17),
    ("Autor del commit (git)", 18),
    ("Integrante", 30),
    ("Commit que lo introdujo", 12),
    ("Fecha de introducción", 17),
    ("Tiempo hasta corrección (días)", 13),
    ("Tiempo hasta corrección", 26),
    ("Vida del defecto: introducción → corrección", 20),
    ("Días abierto (a la fecha del registro)", 12),
    ("Horas registradas (git) — estimación", 14),
    ("Base de la estimación de horas", 42),
    ("Horas reales (completar por el equipo)", 14),
    ("Notas", 60),
]


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout


_cache: dict[str, dict] = {}


def commit(hash_corto: str) -> dict:
    """Fecha de autor, nombre de autor y asunto de un commit; falla si el hash no existe."""
    if hash_corto not in _cache:
        try:
            salida = git("log", "-1", "--format=%H%x1f%h%x1f%an%x1f%aI%x1f%s", hash_corto, "--")
        except subprocess.CalledProcessError:
            sys.exit(f"El commit {hash_corto} no existe en {REPO}")
        completo, corto, autor, fecha, asunto = salida.strip().split("\x1f")
        _cache[hash_corto] = {"hash": completo, "corto": corto, "autor": autor,
                              "fecha": datetime.fromisoformat(fecha), "asunto": asunto}
    return _cache[hash_corto]


def leer_fecha(texto: str) -> tuple[datetime | None, bool]:
    """Devuelve (fecha, tiene_hora). Las fechas curadas están en hora de Lima."""
    if not texto:
        return None, False
    if len(texto) == 10:
        return datetime.strptime(texto, "%Y-%m-%d").replace(tzinfo=LIMA), False
    return datetime.strptime(texto, "%Y-%m-%d %H:%M").replace(tzinfo=LIMA), True


def fmt(fecha: datetime | None, con_hora: bool = True) -> str:
    if fecha is None:
        return ""
    fecha = fecha.astimezone(LIMA)
    return fecha.strftime("%Y-%m-%d %H:%M") if con_hora else fecha.strftime("%Y-%m-%d")


def texto_duracion(delta: timedelta) -> str:
    minutos = int(round(delta.total_seconds() / 60))
    dias, resto = divmod(minutos, 1440)
    horas, mins = divmod(resto, 60)
    if dias:
        return f"{dias} d {horas} h"
    if horas:
        return f"{horas} h {mins} min"
    return f"{mins} min"


def dias(delta: timedelta) -> float:
    return round(delta.total_seconds() / 86400, 2)


def estimar_horas(principal: dict, trabajo: list[dict]) -> tuple[float | str, str]:
    """Lapso entre el primer y el último commit del arreglo, del mismo autor y el mismo día que el principal."""
    dia = principal["fecha"].astimezone(LIMA).date()
    mismos = [c for c in [principal, *trabajo]
              if c["autor"] == principal["autor"] and c["fecha"].astimezone(LIMA).date() == dia]
    mismos = list({c["hash"]: c for c in mismos}.values())
    if len(mismos) < 2:
        return "", "No derivable: un solo commit del arreglo ese día"
    inicio = min(c["fecha"] for c in mismos)
    fin = max(c["fecha"] for c in mismos)
    horas = round((fin - inicio).total_seconds() / 3600, 2)
    lista = ", ".join(c["corto"] for c in sorted(mismos, key=lambda c: c["fecha"]))
    base = f"Lapso entre {len(mismos)} commits del {dia:%d/%m/%Y} ({fmt(inicio)[11:]}–{fmt(fin)[11:]}): {lista}"
    if horas == 0:
        base += ". Lapso 0: commits creados en lote, el esfuerzo real no se ve en git"
    return horas, base


def construir_filas(defectos: list[dict], hoy: datetime) -> list[dict]:
    filas = []
    for d in defectos:
        assert d["severidad"] in SEVERIDADES, d["id"]
        assert d["estado"] in ESTADOS, d["id"]
        deteccion, con_hora = leer_fecha(d.get("fecha_deteccion", ""))
        principal = commit(d["commit_correccion"]) if d.get("commit_correccion") else None
        trabajo = [commit(h) for h in d.get("commits_trabajo", [])]
        intro = commit(d["commit_introduccion"]) if d.get("commit_introduccion") else None
        correccion_sin_commit, _ = leer_fecha(d.get("fecha_correccion_sin_commit", ""))
        fecha_corr = principal["fecha"] if principal else correccion_sin_commit

        t_dias, t_texto = "", ""
        if deteccion and fecha_corr:
            if con_hora and principal:
                delta = fecha_corr - deteccion
                t_dias, t_texto = dias(delta), texto_duracion(delta)
            else:
                n = (fecha_corr.astimezone(LIMA).date() - deteccion.date()).days
                t_dias = n
                t_texto = f"{n} d (detección fechada solo por día)" if n else "Mismo día (detección sin hora)"
            if principal and deteccion > fecha_corr and con_hora:
                t_texto += " — la evidencia de detección es posterior al commit (commits en lote)"
        elif fecha_corr and not deteccion:
            t_texto = "Sin fecha de detección documentada"

        vida_num, vida = "", ""
        if intro and principal:
            delta_vida = principal["fecha"] - intro["fecha"]
            vida_num, vida = dias(delta_vida), f"{texto_duracion(delta_vida)} ({dias(delta_vida)} d)"
        abierto = ""
        if d["estado"] != "corregido" and deteccion:
            abierto = (hoy.date() - deteccion.date()).days

        horas, base = ("", "")
        if principal:
            horas, base = estimar_horas(principal, trabajo)
        elif d["estado"] == "corregido":
            base = "No derivable: corregido sin commit"

        filas.append({
            "ID": d["id"],
            "Título": d["titulo"],
            "Descripción": d["descripcion"],
            "Detección (cómo y dónde)": d["deteccion"],
            "Evidencia": d["evidencia"],
            "Fecha de detección": fmt(deteccion, con_hora),
            "Severidad": d["severidad"],
            "Razón de la severidad": d["razon_severidad"],
            "Módulo": d["modulo"],
            "Estado": d["estado"],
            "Commit de corrección": principal["corto"] if principal else "",
            "Fecha de corrección": fmt(principal["fecha"]) if principal else fmt(correccion_sin_commit, False),
            "Autor del commit (git)": principal["autor"] if principal else "",
            "Integrante": INTEGRANTES.get(principal["autor"], principal["autor"]) if principal else "",
            "Commit que lo introdujo": intro["corto"] if intro else "",
            "Fecha de introducción": fmt(intro["fecha"]) if intro else "",
            "Tiempo hasta corrección (días)": t_dias,
            "Tiempo hasta corrección": t_texto,
            "Vida del defecto: introducción → corrección": vida,
            "Días abierto (a la fecha del registro)": abierto,
            "Horas registradas (git) — estimación": horas,
            "Base de la estimación de horas": base,
            "Horas reales (completar por el equipo)": "",
            "Notas": d.get("notas", ""),
            "_vida_dias": vida_num,
        })
    return filas


def commits_revisados(defectos: list[dict]) -> list[list]:
    """Commits cuyo mensaje sugiere una corrección y el defecto al que se asociaron (o por qué no)."""
    citados: dict[str, set[str]] = {}
    for d in defectos:
        textos = " ".join(str(v) for v in d.values() if isinstance(v, str))
        hashes = set(re.findall(r"\b[0-9a-f]{7}\b", textos))
        hashes |= {d.get("commit_correccion", ""), d.get("commit_introduccion", ""), *d.get("commits_trabajo", [])}
        for h in filter(None, hashes):
            try:
                completo = commit(h)["hash"]
            except SystemExit:
                continue
            citados.setdefault(completo, set()).add(d["id"])
    salida = git("log", "--format=%H%x1f%h%x1f%an%x1f%aI%x1f%s", "-i", "-E", f"--grep={PATRON_COMMITS}")
    filas = []
    for linea in salida.splitlines():
        completo, corto, autor, fecha, asunto = linea.split("\x1f")
        ids = sorted(citados.get(completo, []))
        filas.append([corto, fmt(datetime.fromisoformat(fecha)), autor, asunto, ", ".join(ids),
                      "Asociado" if ids else "Revisado: no se registró como defecto (evidencia, documentación, "
                                             "unión de ramas, funcionalidad nueva o término clínico)"])
    return filas


# ---------------------------------------------------------------- Excel
CABECERA = PatternFill("solid", fgColor="1F4E78")
BLANCO = Font(bold=True, color="FFFFFF")
BORDE = Border(*(Side(style="thin", color="BFBFBF"),) * 4)
COLOR_SEV = {"crítica": "F8CBAD", "alta": "FCE4D6", "media": "FFF2CC", "baja": "E2EFDA"}
COLOR_EST = {"corregido": "E2EFDA", "abierto": "F8CBAD", "aceptado como limitación": "DDEBF7"}


def hoja_tabla(ws, encabezados, filas, anchos, envolver=True):
    ws.append(encabezados)
    for celda in ws[1]:
        celda.fill, celda.font, celda.border = CABECERA, BLANCO, BORDE
        celda.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    for fila in filas:
        ws.append(fila)
    for fila in ws.iter_rows(min_row=2):
        for celda in fila:
            celda.border = BORDE
            celda.alignment = Alignment(wrap_text=envolver, vertical="top")
    for i, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[get_column_letter(i)].width = ancho
    ws.freeze_panes = "B2" if ws.title == "Defectos" else "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(encabezados))}{ws.max_row}"
    ws.row_dimensions[1].height = 45


def resumen(filas: list[dict]) -> list[list]:
    out: list[list] = []
    total = len(filas)

    def bloque(titulo, clave, orden=None):
        conteo = Counter(f[clave] for f in filas)
        claves = orden or sorted(conteo, key=lambda k: (-conteo[k], k))
        out.append([titulo, "Cantidad", "%"])
        for k in claves:
            out.append([k, conteo.get(k, 0), f"{100 * conteo.get(k, 0) / total:.1f} %".replace(".", ",")])
        out.append(["Total", total, "100,0 %"])
        out.append([])

    bloque("Por severidad", "Severidad", SEVERIDADES)
    bloque("Por estado", "Estado", ESTADOS)
    bloque("Por módulo", "Módulo")

    out.append(["Severidad × estado", *ESTADOS, "Total"])
    for s in SEVERIDADES:
        fila = [sum(1 for f in filas if f["Severidad"] == s and f["Estado"] == e) for e in ESTADOS]
        out.append([s, *fila, sum(fila)])
    out.append([])

    corr = [f for f in filas if f["Estado"] == "corregido"]
    out.append(["Corregidos por integrante (autor del commit de corrección)", "Cantidad", ""])
    for k, v in Counter(f["Integrante"] or "Sin commit" for f in corr).most_common():
        out.append([k, v, ""])
    out.append([])

    tiempos = [f["Tiempo hasta corrección (días)"] for f in corr if f["Tiempo hasta corrección (días)"] != ""]
    vidas = [f["_vida_dias"] for f in corr if f["_vida_dias"] != ""]
    horas = [f["Horas registradas (git) — estimación"] for f in corr
             if f["Horas registradas (git) — estimación"] != ""]
    out.append(["Tiempos", "Valor", "Base"])
    out.append(["Mediana del tiempo hasta corrección (días)",
                round(statistics.median(tiempos), 2) if tiempos else "",
                f"{len(tiempos)} de {len(corr)} defectos corregidos tienen fecha de detección documentada"])
    out.append(["Máximo del tiempo hasta corrección (días)", max(tiempos) if tiempos else "", ""])
    out.append(["Mediana de la vida del defecto, introducción → corrección (días)",
                round(statistics.median(vidas), 2) if vidas else "",
                f"{len(vidas)} defectos con commit de introducción identificado"])
    out.append(["Suma de horas registradas (git), estimación",
                round(sum(horas), 2) if horas else "",
                f"{len(horas)} defectos con 2 o más commits del arreglo el mismo día; NO son horas de esfuerzo"])
    out.append(["Horas reales", "", "Sin hojas de tiempo: completar la columna «Horas reales» de la hoja Defectos"])
    return out


METODO = [
    ["Tema", "Detalle"],
    ["Objetivo", "Registro de defectos y horas pedido por el docente para el cierre del proyecto Paciente Virtual "
                 "Adaptativo. Solo incluye defectos con evidencia verificable en el repositorio."],
    ["Fuentes", "1) Historial de git del repositorio (rama main): commits cuyo mensaje dice corrige, corrección, "
                "arregla, fix, error, defecto, bug, falla, alergia, evita, etc., y sus diffs. "
                "2) Carpetas de prueba pruebas/NN_*/ (README, ejecucion/, intentos/ y resultados/), en especial "
                "06_correcciones, 11, 18, 22, 25 (INFORME_TA-011 §6), 26 (INFORME_HU-006 §5), 30, 31, 32, 35, "
                "40, 43 (caja negra, E5.C2b), 44, 47 y TA-007. "
                "3) pruebas_validacion_final/ (fichas de las baterías finales). "
                "4) Sondeo propio del detector de alergias: evidencias/sondeo_alergias.py."],
    ["Qué cuenta como defecto", "Comportamiento distinto del esperado que una prueba, una auditoría, un registro "
                                "de producción o un diff documentan, en el producto, en los datos de los casos o "
                                "en el entorno de pruebas. Las funcionalidades nuevas desarrolladas con pruebas "
                                "en rojo primero (TDD) no se cuentan como defectos."],
    ["Severidad", "crítica: el sistema publicado deja de funcionar o expone datos de otro usuario. "
                  "alta: una función principal falla o se entrega información clínica falsa. "
                  "media: respuesta incompleta o incoherente, defecto de entorno que bloquea pruebas, o resultado "
                  "con alternativa. baja: presentación, trazabilidad o scripts de prueba con alternativa."],
    ["Estado", "corregido: hay un commit (o, en un caso de entorno, una fecha documentada) que lo corrige y una "
               "prueba posterior. abierto: sigue reproduciéndose o no hay corrección. aceptado como limitación: "
               "el equipo lo declara como límite conocido (cuota de Groq, prueba intermitente, datos sin cambio)."],
    ["Fechas", "La fecha de corrección y su autor salen de git (fecha de autor del commit, hora de Lima, UTC-5). "
               "La fecha de detección es la de la evidencia más temprana con fecha: el día del README, el commit "
               "que versionó la evidencia «antes» o la fecha de la corrida. Si la evidencia de detección se "
               "versionó en el mismo lote que la corrección, se deja vacía."],
    ["Tiempo hasta corrección", "Fecha del commit de corrección menos fecha de detección. Si la detección solo "
                                "tiene día, se cuentan días de calendario. Es tiempo transcurrido, no esfuerzo."],
    ["Vida del defecto", "Para los defectos cuyo commit de origen se identificó en el diff: fecha del commit de "
                         "corrección menos fecha del commit que lo introdujo."],
    ["Horas registradas (git)", "ESTIMACIÓN a partir de marcas de tiempo, no horas de trabajo: lapso entre el "
                                "primer y el último commit del arreglo del mismo autor el mismo día. Con un solo "
                                "commit no se puede derivar. Varios commits se crearon en lote (misma hora), así "
                                "que el lapso puede ser 0 aunque el trabajo haya durado más."],
    ["Horas reales", "El proyecto no tiene hojas de tiempo. La columna queda en blanco para que cada integrante la "
                     "complete; este registro no inventa horas de esfuerzo."],
    ["Limitaciones", "1) Sin gestor de incidencias: la fecha de detección falta en varios defectos. "
                     "2) Las marcas de tiempo de git dependen del reloj de cada equipo y de cuándo se creó el "
                     "commit, no de cuándo se trabajó. 3) Un mismo integrante usa dos nombres de autor "
                     "(rodrigoflores2411 y Rodrigo Flores); la columna Integrante los une. 4) Los defectos de entorno "
                     "(.env, Supabase de producción, claves del preview) no siempre tienen commit. 5) La hoja "
                     "Commits revisados lista los commits con palabras clave y si se asociaron a un defecto; los no "
                     "asociados se revisaron a mano."],
    ["Cómo regenerar", "python pruebas_validacion_final/registro_defectos/generar_registro.py  (requiere git y "
                       "openpyxl). Los campos curados están en defectos_curados.json."],
]


def escribir_excel(filas, revisados, hoy):
    wb = Workbook()
    ws = wb.active
    ws.title = "Defectos"
    hoja_tabla(ws, [c for c, _ in COLUMNAS], [[f[c] for c, _ in COLUMNAS] for f in filas],
               [a for _, a in COLUMNAS])
    i_sev = [c for c, _ in COLUMNAS].index("Severidad") + 1
    i_est = [c for c, _ in COLUMNAS].index("Estado") + 1
    i_real = [c for c, _ in COLUMNAS].index("Horas reales (completar por el equipo)") + 1
    for r in range(2, ws.max_row + 1):
        ws.cell(r, i_sev).fill = PatternFill("solid", fgColor=COLOR_SEV[ws.cell(r, i_sev).value])
        ws.cell(r, i_est).fill = PatternFill("solid", fgColor=COLOR_EST[ws.cell(r, i_est).value])
        ws.cell(r, i_real).fill = PatternFill("solid", fgColor="FFFFE0")

    wr = wb.create_sheet("Resumen")
    wr.append([f"Registro de defectos — generado el {hoy:%d/%m/%Y %H:%M} (hora de Lima) desde el commit "
               f"{git('rev-parse', '--short', 'HEAD').strip()}"])
    wr["A1"].font = Font(bold=True, size=12)
    wr.append([])
    for fila in resumen(filas):
        wr.append(fila)
        if fila and fila[0] and len(fila) >= 2 and fila[1] in ("Cantidad", "Valor", *ESTADOS):
            for c in wr[wr.max_row]:
                c.fill, c.font = CABECERA, BLANCO
    for col, ancho in zip("ABCDE", (62, 16, 70, 24, 10)):
        wr.column_dimensions[col].width = ancho
    wr.freeze_panes = "A3"
    wr.auto_filter.ref = None

    wm = wb.create_sheet("Fuentes y método")
    hoja_tabla(wm, METODO[0], METODO[1:], [26, 130])

    wc = wb.create_sheet("Commits revisados")
    hoja_tabla(wc, ["Commit", "Fecha", "Autor (git)", "Asunto", "Defectos", "Clasificación"], revisados,
               [10, 17, 18, 80, 22, 60])
    wb.save(AQUI / "registro_defectos.xlsx")


def escribir_csv(filas):
    with open(AQUI / "registro_defectos.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=[c for c, _ in COLUMNAS], delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)


def escribir_readme(filas, hoy):
    conteo_est = Counter(f["Estado"] for f in filas)
    conteo_sev = Counter(f["Severidad"] for f in filas)
    corr = [f for f in filas if f["Estado"] == "corregido"]
    tiempos = [f["Tiempo hasta corrección (días)"] for f in corr if f["Tiempo hasta corrección (días)"] != ""]
    med = f"{statistics.median(tiempos):.2f}".replace(".", ",") if tiempos else "—"
    tabla = "\n".join(
        f"| {f['ID']} | {f['Título']} | {f['Severidad']} | {f['Estado']} | {f['Commit de corrección'] or '—'} | "
        f"{f['Tiempo hasta corrección'] or '—'} |" for f in filas)
    columnas = "\n".join(f"| {c} | {d} |" for c, d in DESCRIPCION_COLUMNAS)
    texto = f"""# Registro de defectos y horas

Registro pedido por el docente para el cierre del proyecto. Generado el {hoy:%d/%m/%Y} con
[`generar_registro.py`](generar_registro.py) a partir del historial de git y de la lista curada
[`defectos_curados.json`](defectos_curados.json). Solo incluye defectos con evidencia verificable en el repositorio.

## Archivos

| Archivo | Contenido |
|:--|:--|
| [`registro_defectos.xlsx`](registro_defectos.xlsx) | Hojas **Defectos**, **Resumen**, **Fuentes y método** y **Commits revisados** |
| [`registro_defectos.csv`](registro_defectos.csv) | Los mismos datos de la hoja Defectos (UTF-8, separador «;») |
| [`defectos_curados.json`](defectos_curados.json) | Campos decididos a mano: descripción, severidad, estado, evidencia, fecha de detección y commits |
| [`generar_registro.py`](generar_registro.py) | Vuelve a generar todo desde git y el JSON |
| [`evidencias/`](evidencias/) | Sondeo del detector de alergias (DEF-040 y DEF-041), con su salida del 16/12/2026 |

## Resumen

- **{len(filas)} defectos**: {conteo_est['corregido']} corregidos, {conteo_est['abierto']} abiertos y
  {conteo_est['aceptado como limitación']} aceptados como limitación.
- Por severidad: {conteo_sev['crítica']} críticos, {conteo_sev['alta']} altos, {conteo_sev['media']} medios y
  {conteo_sev['baja']} bajos.
- Mediana del tiempo hasta la corrección: **{med} días** ({len(tiempos)} de {len(corr)} corregidos tienen fecha de
  detección documentada).

| ID | Defecto | Severidad | Estado | Corrección | Tiempo hasta corrección |
|:--|:--|:--|:--|:--|:--|
{tabla}

## Columnas de la hoja Defectos

| Columna | Qué contiene |
|:--|:--|
{columnas}

## Método

1. Se listaron los commits cuyo mensaje sugiere una corrección (`git log -i -E --grep` con corrige, corrección,
   arregla, fix, error, defecto, bug, falla, alergia, evita…) y se leyó su diff. La hoja **Commits revisados**
   muestra cada uno y el defecto al que se asoció, o por qué no se asoció.
2. Se recorrieron las carpetas `pruebas/NN_*/` (README, `ejecucion/`, `intentos/`, `resultados/`) y los informes
   con tabla de defectos (`INFORME_TA-011.md` §6 e `INFORME_HU-006.md` §5), además de las corridas de la validación
   final (caja negra, agentes, disponibilidad y E2E).
3. Para el motor de seguridad se compararon las versiones de `backend/server/engine/safety/service.py` antes y
   después de `5b1dc7b` con [`evidencias/sondeo_alergias.py`](evidencias/sondeo_alergias.py).
4. La fecha y el autor de cada corrección salen de git; el resto lo decide una persona en el JSON.

**Horas.** El proyecto no tiene hojas de tiempo y este registro no inventa horas de esfuerzo:

- *Tiempo hasta corrección*: tiempo transcurrido entre la evidencia de detección y el commit de corrección.
- *Horas registradas (git) — estimación*: lapso entre el primer y el último commit del mismo arreglo, del mismo
  autor y el mismo día. Varios commits se crearon en lote, así que el lapso puede ser 0; no son horas de trabajo.
- *Horas reales (completar por el equipo)*: en blanco, para que cada integrante anote su esfuerzo.

## Limitaciones

- Sin gestor de incidencias, varios defectos no tienen fecha de detección separada de la corrección.
- Las marcas de tiempo de git son de creación del commit, no del trabajo; dependen del reloj de cada equipo.
- Los defectos de entorno (`.env`, Supabase de producción, claves del preview de Vercel) no siempre tienen commit.
- Un integrante aparece con dos nombres de autor (`rodrigoflores2411` y `Rodrigo Flores`); la columna Integrante
  los une.

## Cómo regenerarlo

```powershell
backend\\.venv\\Scripts\\python.exe pruebas_validacion_final\\registro_defectos\\generar_registro.py
```

Para repetir el sondeo de alergias (desde `backend`):

```powershell
.venv\\Scripts\\python.exe ..\\pruebas_validacion_final\\registro_defectos\\evidencias\\sondeo_alergias.py
```
"""
    (AQUI / "README.md").write_text(texto, encoding="utf-8")


DESCRIPCION_COLUMNAS = [
    ("ID", "Identificador DEF-NNN"),
    ("Título / Descripción", "Qué falla y cómo se manifiesta"),
    ("Detección (cómo y dónde)", "Prueba, auditoría o registro que lo mostró"),
    ("Evidencia", "Rutas del repositorio o commits donde se comprueba"),
    ("Fecha de detección", "Fecha de la evidencia más temprana (hora de Lima); vacía si no hay una separada"),
    ("Severidad / Razón", "crítica, alta, media o baja, con el motivo en una línea"),
    ("Módulo", "Parte del sistema afectada"),
    ("Estado", "corregido, abierto o aceptado como limitación"),
    ("Commit de corrección / Fecha / Autor (git) / Integrante", "Datos del commit que corrige, leídos de git"),
    ("Commit que lo introdujo / Fecha de introducción", "Solo si el diff permite identificarlo"),
    ("Tiempo hasta corrección (días y texto)", "Fecha de corrección menos fecha de detección"),
    ("Vida del defecto", "Fecha de corrección menos fecha del commit que lo introdujo"),
    ("Días abierto", "Para abiertos y limitaciones: días desde la detección hasta la fecha del registro"),
    ("Horas registradas (git) — estimación / Base", "Lapso entre commits del arreglo el mismo día; ver Método"),
    ("Horas reales (completar por el equipo)", "En blanco: no hay hojas de tiempo"),
    ("Notas", "Contexto, mitigaciones y relación con otros defectos"),
]


def main():
    datos = json.loads((AQUI / "defectos_curados.json").read_text(encoding="utf-8"))
    defectos = datos["defectos"]
    ids = [d["id"] for d in defectos]
    assert len(ids) == len(set(ids)), "IDs repetidos"
    hoy = datetime.now(LIMA)
    filas = construir_filas(defectos, hoy)
    revisados = commits_revisados(defectos)
    escribir_excel(filas, revisados, hoy)
    escribir_csv(filas)
    escribir_readme(filas, hoy)
    est = Counter(f["Estado"] for f in filas)
    sev = Counter(f["Severidad"] for f in filas)
    print(f"{len(filas)} defectos | estado: {dict(est)} | severidad: {dict(sev)}")
    print(f"Commits revisados: {len(revisados)} ({sum(1 for r in revisados if r[4])} asociados)")
    print(f"Salidas en {AQUI}")


if __name__ == "__main__":
    main()
