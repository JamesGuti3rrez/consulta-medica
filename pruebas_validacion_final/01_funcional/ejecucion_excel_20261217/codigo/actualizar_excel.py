"""Copia el Excel del plan de pruebas y le vuelca los resultados de la corrida con Selenium.

Escribe pruebas_validacion_final/01_funcional/03_Plan_de_Pruebas_ejecutado_20261217.xlsx:
  - «Matriz de Pruebas»: Estado y Comentarios de cada caso ejecutado; los casos 7.x y 8.x, que son otras baterías,
    quedan con su estado y un comentario «Cubierto por batería NN»; el resumen se recalcula.
  - «Ejecución 17-12-2026» (hoja nueva): fecha y hora, quién ejecutó, máquina, versiones, commit, comando,
    configuración del backend, resumen por caso y el detalle de cada paso.
  - «Caso de Prueba X.Y»: una hoja por caso ejecutado con el mismo formato de las hojas de detalle existentes y la
    columna «Resultado de la prueba» llena con lo observado y el nombre del archivo de evidencia. Las siete hojas que
    ya existían se actualizan en su lugar.
El resto de las hojas se conserva tal cual (openpyxl mantiene estilos, combinaciones y validaciones).

Uso, desde la raíz del repositorio:
  backend\\.venv\\Scripts\\python.exe pruebas_validacion_final\\01_funcional\\ejecucion_excel_20261217\\codigo\\actualizar_excel.py
      [--excel Entregables/Documentos_Cierre/03_Plan_de_Pruebas.xlsx] [--resultados <carpeta>] [--e2e <carpeta>] [--salida <xlsx>]
"""
from __future__ import annotations

import argparse
import copy
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[3]
EJECUCION = AQUI.parent
HOJA_EJECUCION = "Ejecución 17-12-2026"
FECHA = "17/12/2026"

ESTADO_EXCEL = {"PASA": "PASE", "FALLA": "FALLA", "BLOQUEADO": "BLOQUEADO", "OBSERVADO": "OBSERVADO"}
COLOR = {"PASE": "0000A050", "FALLA": "00C00000", "OBSERVADO": "00B26B00", "BLOQUEADO": "007F7F7F", "PENDIENTE": "00C00000"}

# Casos que son otras baterías o que no se ejecutan con Selenium: comentario y estado sin cambios.
OTRAS_BATERIAS = {
    "6.5": "No se re-ejecutó en esta corrida: cliente Android (APK), requiere emulador o teléfono; fuera del alcance de Selenium.",
    "7.0": "No se ejecuta con Selenium: validación con usuarios y cuestionario SUS (protocolo en 04_Documento_de_Validacion.docx).",
    "7.1": "No se ejecuta con Selenium: revisión clínica humana de los casos.",
    "7.2": "Cubierto por la batería RAG (backend/tests/rag y TA-023, hoja «RAG»); no se re-ejecuta en esta corrida.",
    "7.3": "Cubierto por batería 07 (carga, arnés TA-024); no se re-ejecuta en esta corrida (la consigna es backend local).",
    "7.4": "Cubierto por la batería RAG (RAGAS, hoja «RAG»); no se re-ejecuta en esta corrida.",
    "7.5": "Monitor de disponibilidad en pruebas/40_disponibilidad; no se ejecuta en esta corrida.",
    "7.6": "Batería del duelo de modelos (pruebas/41_duelo_modelos); no se re-ejecuta en esta corrida.",
    "7.7": "Cubierto por batería 06 (agentes, experimento en LangSmith); no se re-ejecuta en esta corrida.",
    "8.0": "Cubierto por batería 04 (caja blanca, pytest-cov); no se re-ejecuta en esta corrida.",
    "8.1": "Cubierto por batería 02 (unitaria); no se re-ejecuta en esta corrida.",
    "8.2": "Cubierto por batería 05 (integración); no se re-ejecuta en esta corrida.",
    "8.3": "Cubierto por batería 01 (funcional, suites de aceptación con pytest); esta corrida ejecuta los casos 1.0–6.6 con Selenium.",
    "8.4": "Cubierto por batería 03 (caja negra); no se re-ejecuta en esta corrida.",
    "8.6": "Cubierto por la batería RAG (pytest del recuperador y TA-023); no se re-ejecuta en esta corrida.",
}


def estado_caso(pasos: list[dict]) -> str:
    c = Counter(p["resultado"] for p in pasos)
    if c["FALLA"]:
        return "FALLA"
    if c["PASA"] == len(pasos):
        return "PASE"
    if c["BLOQUEADO"] == len(pasos):
        return "BLOQUEADO"
    return "OBSERVADO"


def texto_resultado(p: dict) -> str:
    partes = [ESTADO_EXCEL[p["resultado"]]]
    if p.get("observado"):
        obs = p["observado"]
        partes.append(obs if len(obs) <= 420 else obs[:417] + "…")
    archivos = [x for x in (p.get("captura"), p.get("evidencia")) if x]
    if archivos:
        partes.append("Evidencia: " + ", ".join(Path(a).name for a in archivos))
    return "\n".join(partes)


def alto_fila(ws, fila: int, columnas=("A", "B", "C", "D"), minimo: float = 15) -> None:
    """Alto de fila suficiente para el texto envuelto (Excel no lo recalcula al abrir un archivo de openpyxl)."""
    lineas = 1
    for col in columnas:
        valor = ws[f"{col}{fila}"].value
        if valor is None:
            continue
        ancho = ws.column_dimensions[col].width or 10
        if col == "B" and ws[f"B{fila}"].coordinate in {str(r).split(":")[0] for r in ws.merged_cells.ranges}:
            ancho = sum((ws.column_dimensions[c].width or 10) for c in ("B", "C", "D"))
        por_linea = max(8, int(ancho * 1.15))
        n = sum(max(1, -(-len(parte) // por_linea)) for parte in str(valor).split("\n"))
        lineas = max(lineas, n)
    ws.row_dimensions[fila].height = max(minimo, 13.5 * lineas + 3)


def corto(texto: str, n: int) -> str:
    texto = str(texto)
    if len(texto) <= n:
        return texto.rstrip(".")
    return texto[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def antes(texto) -> str:
    texto = str(texto or "").strip()
    if not texto:
        return ""
    return "\n" + (texto if texto.lower().startswith("antes") else "Antes: " + texto)


def copiar_estilo(origen, destino):
    destino.font = copy.copy(origen.font)
    destino.fill = copy.copy(origen.fill)
    destino.border = copy.copy(origen.border)
    destino.alignment = copy.copy(origen.alignment)
    destino.number_format = origen.number_format


def hoja_detalle(wb, plantilla, caso: dict, pasos: list[dict], meta: dict, existente) -> None:
    cid = caso["id"]
    titulo = f"Caso de Prueba {cid}"
    if existente is not None and len([r for r in range(9, existente.max_row + 1)
                                      if str(existente[f"A{r}"].value or "").startswith("Paso ")]) == len(pasos):
        ws = existente
        for i, p in enumerate(pasos):
            celda = ws[f"D{9 + i}"]
            celda.value = texto_resultado(p)
            celda.alignment = Alignment(wrap_text=True, vertical="top")
            celda.font = Font(name=celda.font.name, size=celda.font.sz, bold=True,
                              color=COLOR.get(ESTADO_EXCEL[p["resultado"]], "00000000"))
        fila_prob = 9 + len(pasos)
        fila_com = fila_prob + 1
        problemas_previos = ws[f"B{fila_prob}"].value or ""
        comentarios_previos = ws[f"B{fila_com}"].value or ""
    else:
        if existente is not None:
            wb.remove(existente)
        ws = wb.copy_worksheet(plantilla)
        ws.title = titulo
        for rango in list(ws.merged_cells.ranges):
            if rango.min_row >= 9:
                ws.unmerge_cells(str(rango))
        estilo_paso = [plantilla.cell(9, c) for c in range(1, 5)]
        estilo_prob = [plantilla.cell(14, c) for c in range(1, 5)]
        for r in range(9, max(ws.max_row, 9 + len(pasos) + 2) + 1):
            for c in range(1, 5):
                ws.cell(r, c).value = None
                ws.cell(r, c).style = "Normal"
            ws.row_dimensions[r].height = None
        ws["B2"] = cid
        ws["B3"] = caso["area"]
        ws["B4"] = caso["nombre"]
        ws["B5"] = caso["rol"]
        ws["B6"] = meta["ejecutado_por"]
        ws["B7"] = caso["login"]
        for i, p in enumerate(pasos):
            r = 9 + i
            for c in range(4):
                copiar_estilo(estilo_paso[c], ws.cell(r, c + 1))
            ws.cell(r, 1).value = p["descripcion"]
            ws.cell(r, 2).value = p.get("datos") or "—"
            ws.cell(r, 3).value = p["esperado"]
            d = ws.cell(r, 4)
            d.value = texto_resultado(p)
            d.alignment = Alignment(wrap_text=True, vertical="top")
            d.font = Font(name=estilo_paso[3].font.name, size=estilo_paso[3].font.sz, bold=True,
                          color=COLOR.get(ESTADO_EXCEL[p["resultado"]], "00000000"))
        fila_prob = 9 + len(pasos)
        fila_com = fila_prob + 1
        for r, etiqueta in ((fila_prob, "Problemas encontrados"), (fila_com, "Otros comentarios:")):
            for c in range(4):
                copiar_estilo(estilo_prob[c], ws.cell(r, c + 1))
            ws.cell(r, 1).value = etiqueta
            ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
            ws.row_dimensions[r].height = 32
        problemas_previos = comentarios_previos = ""
    no_pasa = [p for p in pasos if p["resultado"] != "PASA"]
    problemas = "; ".join(f"Paso {p['paso']} {ESTADO_EXCEL[p['resultado']].lower()}: {p['observado'][:220]}" for p in no_pasa)
    ws[f"B{fila_prob}"] = (f"Ejecución {FECHA}: {problemas}" if problemas else f"Ejecución {FECHA}: ninguno.") + \
        antes(problemas_previos)
    ws[f"B{fila_com}"] = (f"Ejecutado el {FECHA} por {meta['ejecutado_por']} con Selenium {meta['navegador'].get('selenium')} y "
                          f"Chrome {meta['navegador'].get('version_navegador')} sin ventana contra el backend local (commit "
                          f"{meta['commit'][:7]})"
                          + ("" if meta.get("modelo_real", True) else
                             ", sin el modelo real: proveedor local de desarrollo porque la cuota diaria de Groq estaba agotada")
                          + ". Evidencia: pruebas_validacion_final/01_funcional/ejecucion_excel_20261217/resultados/ "
                          f"(capturas/caso_{cid}_paso*.png, evidencias/, resultados.json)."
                          + antes(comentarios_previos))
    ws.column_dimensions["D"].width = 62
    for r in (fila_prob, fila_com):
        ws[f"B{r}"].alignment = Alignment(wrap_text=True, vertical="top")
        alto_fila(ws, r, ("B",), 32)
    for r in range(9, 9 + len(pasos)):
        alto_fila(ws, r)
    ws["A1"] = (f"Esta hoja documenta el caso {cid} de la Matriz de Pruebas y su ejecución del {FECHA} con Selenium; el "
                f"resultado de cada paso se trasladó a la columna Estado de la matriz.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--excel", default=str(RAIZ / "Entregables" / "Documentos_Cierre" / "03_Plan_de_Pruebas.xlsx"))
    ap.add_argument("--resultados", default=str(EJECUCION / "resultados"))
    ap.add_argument("--e2e", default=str(RAIZ / "pruebas_validacion_final" / "09_e2e" / "selenium_20261217" / "resultados"))
    ap.add_argument("--salida", default=str(RAIZ / "pruebas_validacion_final" / "01_funcional" / "03_Plan_de_Pruebas_ejecutado_20261217.xlsx"))
    args = ap.parse_args()

    res = json.loads((Path(args.resultados) / "resultados.json").read_text(encoding="utf-8"))
    meta = json.loads((Path(args.resultados) / "ejecucion.json").read_text(encoding="utf-8"))
    e2e = None
    if (Path(args.e2e) / "ejecucion.json").exists():
        e2e = json.loads((Path(args.e2e) / "ejecucion.json").read_text(encoding="utf-8"))
    pasos_por_caso: dict[str, list] = {}
    for p in res["pasos"]:
        pasos_por_caso.setdefault(p["caso"], []).append(p)
    casos = {c["id"]: c for c in meta["casos"]}

    wb = openpyxl.load_workbook(args.excel)
    m = wb["Matriz de Pruebas"]
    estados = {}
    for r in range(8, m.max_row + 1):
        cid = str(m[f"A{r}"].value or "").strip()
        if not cid or not cid[0].isdigit():
            continue
        d, f = m[f"D{r}"], m[f"F{r}"]
        if cid in pasos_por_caso:
            pasos = pasos_por_caso[cid]
            est = estado_caso(pasos)
            c = Counter(p["resultado"] for p in pasos)
            partes = [f"{c['PASA']}/{len(pasos)} pasos pasan"] + [f"{c[k]} {k.lower()}" for k in ("FALLA", "OBSERVADO", "BLOQUEADO") if c[k]]
            DEP = "No se ejecutó: falló o quedó bloqueado un paso previo"
            notas = "; ".join(f"P{p['paso']} {p['resultado'].lower()}: {corto(p['observado'], 170)}"
                              for p in pasos if p["resultado"] != "PASA" and not p["observado"].startswith(DEP))
            dependientes = [str(p["paso"]) for p in pasos if p["observado"].startswith(DEP)]
            if dependientes:
                notas += f"; P{', P'.join(dependientes)} sin ejecutar porque dependen de un paso previo"
            notas = notas.strip("; ") + "." if notas else ""
            d.value = est
            f.value = (f"{FECHA}, Selenium contra backend local con el modelo real: {', '.join(partes)}." + (f" {notas}" if notas else "")
                       + f" Detalle: hoja «Caso de Prueba {cid}».")
            estados[cid] = est
        elif cid == "8.5" and e2e:
            r_ = e2e["resumen"]
            f.value = (f"Cubierto por batería 09 (E2E): repetida el {FECHA} con Selenium y video contra el backend local y el modelo real, "
                       f"{r_['PASA']}/{r_['total']} pasos pasan (pruebas_validacion_final/09_e2e/selenium_20261217). "
                       f"Antes: {f.value or ''}")
            d.value = "PASE" if r_["PASA"] == r_["total"] else ("FALLA" if r_.get("FALLA") else "OBSERVADO")
        elif cid in OTRAS_BATERIAS:
            f.value = OTRAS_BATERIAS[cid] + (f" Antes: {f.value}" if f.value else "")
        else:
            continue
        d.font = Font(name=d.font.name, size=d.font.sz, bold=True, color=COLOR.get(d.value, "00000000"))
        f.alignment = Alignment(wrap_text=True, vertical=f.alignment.vertical or "center")
        previo = m.row_dimensions[r].height
        alto_fila(m, r, ("B", "F"))
        if previo and m.row_dimensions[r].height < previo:
            m.row_dimensions[r].height = previo
    # La lista desplegable de Estado admite BLOQUEADO.
    for dv in m.data_validations.dataValidation:
        if dv.formula1 and "PASE" in dv.formula1 and "BLOQUEADO" not in dv.formula1:
            dv.formula1 = dv.formula1.rstrip('"') + ',BLOQUEADO"'
    # Resumen al pie de la matriz.
    valores = Counter(str(m[f"D{r}"].value) for r in range(8, m.max_row + 1)
                      if str(m[f"A{r}"].value or "").strip()[:1].isdigit())
    fila_total = next(r for r in range(60, m.max_row + 1) if m[f"B{r}"].value == "Casos de prueba")
    m[f"C{fila_total}"] = sum(valores.values())
    r = fila_total + 1
    for etiqueta in ("PASE", "OBSERVADO", "FALLA", "PENDIENTE", "BLOQUEADO"):
        if m[f"B{r}"].value != etiqueta:
            copiar_estilo(m[f"B{r - 1}"], m[f"B{r}"])
            copiar_estilo(m[f"C{r - 1}"], m[f"C{r}"])
            m[f"B{r}"] = etiqueta
        m[f"C{r}"] = valores.get(etiqueta, 0)
        r += 1
    m[f"B{r + 1}"] = (f"Estados de los casos 1.0–6.6 actualizados con la ejecución del {FECHA} (hoja «{HOJA_EJECUCION}»). "
                      f"BLOQUEADO: no ejecutable en el entorno local acordado; el motivo está en el comentario del caso.")

    # Hoja de la ejecución.
    if HOJA_EJECUCION in wb.sheetnames:
        wb.remove(wb[HOJA_EJECUCION])
    ws = wb.create_sheet(HOJA_EJECUCION, index=1)
    negrita = Font(name="Arial", size=10, bold=True)
    normal = Font(name="Arial", size=10)
    cab_fill = PatternFill("solid", fgColor="00DCE6F1")
    ws["A1"] = f"Ejecución de las pruebas funcionales del Excel con Selenium · {FECHA}"
    ws["A1"].font = Font(name="Arial", size=14, bold=True)
    maq, nav, git = meta["maquina"], meta["navegador"], meta.get("git", {})
    servidores = meta.get("servidores", {})
    perfil = servidores.get("local", {}).get("perfil", {})
    filas_cab = [
        ("Fecha y hora", f"{meta['inicio'].replace('T', ' ')} a {meta['fin'].replace('T', ' ')} ({meta['duracion_min']} min)"),
        ("Ejecutado por", meta["ejecutado_por"]),
        ("Máquina", f"{maq.get('sistema')} · CPU {maq.get('cpu')} · RAM {maq.get('ram_gb')} GB"),
        ("Navegador", f"Google Chrome {nav.get('version_navegador')} · ChromeDriver {nav.get('chromedriver')} · Selenium {nav.get('selenium')}"),
        ("Python / Node", f"Python {maq.get('python')} · Node {meta.get('node', '')}"),
        ("Commit", f"{meta['commit']} (git -C <repo> rev-parse HEAD)"),
        ("Árbol de trabajo", f"{len(git.get('archivos_versionados_modificados', []))} archivos versionados con cambios sin confirmar "
                             f"al momento de la corrida (ver ejecucion.json)"),
        ("Comando", meta["comando"]),
        ("Backend", "Local (uvicorn server.main:app) · " + ", ".join(f"{k}={v}" for k, v in perfil.items() if v != "")),
        ("Servidor de grupos", "Segundo backend local con SESSION_STORE=supabase solo para los casos 5.1 y 5.2 "
                               "(las actividades de grupo exigen sesiones persistentes); sesiones borradas al terminar."
                               if "grupos" in servidores else "—"),
        ("Modelo", (f"{servidores.get('local', {}).get('del_env', {}).get('GROQ_MODEL', '')} vía Groq · {meta['groq']['turnos']} "
                    f"turnos, {meta['groq']['http_503']} HTTP 503, {meta['groq']['http_429']} HTTP 429")
                   if meta.get("modelo_real", True) else
                   (f"Sin el modelo real: proveedor local de desarrollo del backend "
                    f"(modo {meta.get('estado_ia', {}).get('local', {}).get('llm_mode', '?')}; {meta['groq']['turnos']} turnos "
                    f"atendidos por él). Motivo: {meta.get('motivo_sin_modelo')}")),
        ("Cuentas temporales", f"{meta['limpieza_supabase']['cuentas_creadas']} creadas y {meta['limpieza_supabase']['cuentas_borradas']} "
                               f"borradas en Supabase Auth; {meta['limpieza_supabase']['sesiones_borradas']} sesiones borradas"),
        ("Resultado", ", ".join(f"{k}: {v}" for k, v in meta["resumen_pasos"].items())),
    ]
    for i, (k, v) in enumerate(filas_cab, start=3):
        ws.cell(i, 1, k).font = negrita
        ws.cell(i, 2, v).font = normal
        ws.cell(i, 2).alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=10)
    r = 3 + len(filas_cab) + 1
    ws.cell(r, 1, "Resumen por caso").font = Font(name="Arial", size=12, bold=True)
    r += 1
    cab = ["Caso", "Nombre", "Pasos", "PASA", "FALLA", "OBSERVADO", "BLOQUEADO", "Estado en la matriz", "Duración (s)", "Hoja de detalle"]
    for j, t in enumerate(cab, start=1):
        c = ws.cell(r, j, t)
        c.font, c.fill = negrita, cab_fill
    for cid, pasos in pasos_por_caso.items():
        r += 1
        c = Counter(p["resultado"] for p in pasos)
        vals = [cid, casos.get(cid, {}).get("nombre", ""), len(pasos), c["PASA"], c["FALLA"], c["OBSERVADO"], c["BLOQUEADO"],
                estados.get(cid, ""), casos.get(cid, {}).get("duracion_s"), f"Caso de Prueba {cid}"]
        for j, v in enumerate(vals, start=1):
            ws.cell(r, j, v).font = normal
        ws.cell(r, 8).font = Font(name="Arial", size=10, bold=True, color=COLOR.get(estados.get(cid, ""), "00000000"))
    r += 2
    ws.cell(r, 1, "Detalle por paso").font = Font(name="Arial", size=12, bold=True)
    r += 1
    fila_detalle = r
    cab = ["Caso", "Paso", "Descripción", "Datos", "Resultado esperado", "Resultado observado", "Resultado", "Duración (ms)",
           "Captura", "Evidencia"]
    for j, t in enumerate(cab, start=1):
        c = ws.cell(r, j, t)
        c.font, c.fill = negrita, cab_fill
    for p in res["pasos"]:
        r += 1
        vals = [p["caso"], p["paso"], p["descripcion"], p.get("datos"), p["esperado"], p["observado"], p["resultado"],
                p["duracion_ms"], p.get("captura"), p.get("evidencia")]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(r, j, v)
            c.font = normal
            c.alignment = Alignment(wrap_text=j in (3, 4, 5, 6), vertical="top")
        ws.cell(r, 7).font = Font(name="Arial", size=10, bold=True, color=COLOR.get(ESTADO_EXCEL[p["resultado"]], "00000000"))
    anchos = [16, 44, 34, 30, 44, 70, 14, 13, 30, 30]
    for j, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[get_column_letter(j)].width = ancho

    def lineas(valor, ancho):
        por_linea = max(8, int(ancho * 1.15))
        return sum(max(1, -(-len(x) // por_linea)) for x in str(valor or "").split("\n"))

    for i in range(3, 3 + len(filas_cab)):  # cabecera: valor combinado de B a J
        ws.row_dimensions[i].height = 13.5 * lineas(ws.cell(i, 2).value, sum(anchos[1:])) + 3
    for i in range(fila_detalle + 1, r + 1):  # detalle por paso: columnas envueltas C a F
        n = max(lineas(ws.cell(i, j).value, anchos[j - 1]) for j in (3, 4, 5, 6))
        ws.row_dimensions[i].height = 13.5 * n + 3

    # Hojas de detalle: una por caso ejecutado, con el formato de las existentes.
    plantilla = wb["Caso de Prueba 1.0"]
    plantilla_copia = wb.copy_worksheet(plantilla)
    plantilla_copia.title = "_plantilla"
    for cid in pasos_por_caso:
        titulo = f"Caso de Prueba {cid}"
        existente = wb[titulo] if titulo in wb.sheetnames else None
        hoja_detalle(wb, plantilla_copia, casos.get(cid, {"id": cid, "nombre": "", "area": "", "rol": "", "login": ""}) | {"id": cid},
                     pasos_por_caso[cid], meta, existente)
    wb.remove(plantilla_copia)
    # Orden: matriz, ejecución, resumen por tipo, hojas de caso en orden numérico, y el resto como estaban.
    def clave(nombre):
        return tuple(int(x) for x in nombre.split()[-1].split("."))
    hojas = wb._sheets
    detalle = sorted([h for h in hojas if h.title.startswith("Caso de Prueba ")], key=lambda h: clave(h.title))
    resto = [h for h in hojas if not h.title.startswith("Caso de Prueba ")]
    pos = next(i for i, h in enumerate(resto) if h.title == "Resumen por tipo") + 1
    wb._sheets = resto[:pos] + detalle + resto[pos:]
    wb.active = 0
    salida = Path(args.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(salida)
    print(f"Excel actualizado: {salida}")
    print("Estados:", dict(Counter(estados.values())))


if __name__ == "__main__":
    main()
