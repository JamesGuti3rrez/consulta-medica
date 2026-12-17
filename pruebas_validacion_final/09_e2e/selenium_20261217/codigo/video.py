"""Grabación de video de los recorridos E2E.

Cada Chrome se graba con el screencast de DevTools (Page.startScreencast): el navegador entrega un JPEG cada vez que
cambia lo que se ve en la ventana. Se toma como máximo un cuadro cada 0,1 s (10 fps) con la hora en que llegó, y
ffmpeg (imageio-ffmpeg) arma después un MP4 H.264 en el que cada cuadro dura hasta la llegada del siguiente. Así el
video no depende de que la ventana esté visible en el escritorio ni de capturar la pantalla del equipo.
"""
from __future__ import annotations

import base64
import json
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

import imageio_ffmpeg
import requests
import websocket
from PIL import Image, ImageDraw, ImageFont

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
LIENZO = (1920, 1080)
FPS = 10
FONDO = (11, 18, 32)


class GrabadorCDP:
    """Graba la pestaña activa de un driver de Selenium en una carpeta de cuadros JPEG."""

    def __init__(self, driver, carpeta: Path, intervalo: float = 0.1):
        self.carpeta = carpeta
        self.intervalo = intervalo
        self.cuadros: list[tuple[float, Path]] = []
        self._parar = threading.Event()
        self._hilo = None
        self._error = None
        direccion = driver.capabilities["goog:chromeOptions"]["debuggerAddress"]
        objetivos = requests.get(f"http://{direccion}/json", timeout=10).json()
        handle = driver.current_window_handle
        pagina = next((o for o in objetivos if o.get("id") == handle), None) or \
            next(o for o in objetivos if o.get("type") == "page")
        self._ws_url = pagina["webSocketDebuggerUrl"]

    def iniciar(self) -> "GrabadorCDP":
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()
        return self

    def _guardar(self, t: float, datos: str) -> None:
        ruta = self.carpeta / f"c{len(self.cuadros):06d}.jpg"
        ruta.write_bytes(base64.b64decode(datos))
        self.cuadros.append((t, ruta))

    def _bucle(self) -> None:
        try:
            ws = websocket.create_connection(self._ws_url, suppress_origin=True, timeout=5, enable_multithread=True)
        except Exception as exc:  # noqa: BLE001
            self._error = f"no se pudo conectar al screencast: {exc}"
            return
        ws.settimeout(0.05)
        n = 1
        ws.send(json.dumps({"id": n, "method": "Page.startScreencast",
                            "params": {"format": "jpeg", "quality": 72, "maxWidth": 1920, "maxHeight": 1080}}))
        ultimo_guardado = 0.0
        pendiente = None
        while not self._parar.is_set():
            ahora = time.time()
            if pendiente and ahora - ultimo_guardado >= self.intervalo:
                self._guardar(*pendiente)
                ultimo_guardado, pendiente = ahora, None
            try:
                msg = json.loads(ws.recv())
            except websocket.WebSocketTimeoutException:
                continue
            except Exception as exc:  # noqa: BLE001
                self._error = f"screencast interrumpido: {exc.__class__.__name__}"
                break
            if msg.get("method") == "Page.screencastFrame":
                p = msg["params"]
                n += 1
                try:
                    ws.send(json.dumps({"id": n, "method": "Page.screencastFrameAck",
                                        "params": {"sessionId": p["sessionId"]}}))
                except Exception:  # noqa: BLE001
                    pass
                t = time.time()
                if t - ultimo_guardado >= self.intervalo:
                    self._guardar(t, p["data"])
                    ultimo_guardado, pendiente = t, None
                else:
                    pendiente = (t, p["data"])
        if pendiente:
            self._guardar(*pendiente)
        try:
            n += 1
            ws.send(json.dumps({"id": n, "method": "Page.stopScreencast"}))
            ws.close()
        except Exception:  # noqa: BLE001
            pass

    def detener(self) -> None:
        self._parar.set()
        if self._hilo:
            self._hilo.join(10)

    @property
    def error(self):
        return self._error


def _lista_concat(cuadros: list[tuple[float, Path]], fin: float, ruta: Path) -> None:
    lineas = []
    for i, (t, archivo) in enumerate(cuadros):
        siguiente = cuadros[i + 1][0] if i + 1 < len(cuadros) else fin
        dur = max(0.04, siguiente - t)
        lineas.append(f"file '{archivo.as_posix()}'")
        lineas.append(f"duration {dur:.3f}")
    if cuadros:
        lineas.append(f"file '{cuadros[-1][1].as_posix()}'")
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def _filtro() -> str:
    w, h = LIENZO
    return (f"scale={w}:{h}:force_original_aspect_ratio=decrease:eval=frame,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x0b1220,fps={FPS},format=yuv420p")


def armar_video(cuadros: list[tuple[float, Path]], inicio: float, fin: float, salida: Path) -> Path:
    """MP4 H.264 1920×1080 a 10 fps con los cuadros entre inicio y fin (el primero se adelanta a inicio)."""
    if not cuadros:
        raise RuntimeError("no hay cuadros para armar el video")
    cuadros = sorted(cuadros)
    previos = [c for c in cuadros if c[0] <= inicio]
    dentro = [c for c in cuadros if inicio < c[0] <= fin]
    lista = ([(inicio, previos[-1][1])] if previos else []) + dentro
    if not lista:
        lista = [(inicio, cuadros[0][1])]
    lista[0] = (inicio, lista[0][1])
    concat = salida.with_suffix(".txt")
    _lista_concat(lista, fin, concat)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-vf", _filtro(), "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(salida)], check=True)
    concat.unlink(missing_ok=True)
    return salida


def armar_video_tramos(tramos: list[tuple[float, float, list[tuple[float, Path]]]], salida: Path) -> Path:
    """Video de un recorrido con varios navegadores: cada tramo (inicio, fin, cuadros) muestra uno de ellos."""
    lista: list[tuple[float, Path]] = []
    for inicio, fin, cuadros in tramos:
        cuadros = sorted(cuadros)
        previos = [c for c in cuadros if c[0] <= inicio]
        dentro = [c for c in cuadros if inicio < c[0] <= fin]
        parte = ([(inicio, previos[-1][1])] if previos else ([(inicio, cuadros[0][1])] if cuadros else [])) + dentro
        lista.extend(parte)
    fin_total = tramos[-1][1]
    concat = salida.with_suffix(".txt")
    _lista_concat(lista, fin_total, concat)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-vf", _filtro(), "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(salida)], check=True)
    concat.unlink(missing_ok=True)
    return salida


def _fuente(tam: int, negrita: bool = False):
    for nombre in (("seguisb.ttf", "arialbd.ttf") if negrita else ("segoeui.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / nombre), tam)
        except OSError:
            continue
    return ImageFont.load_default()


def portada(lineas: list[tuple[str, int, bool, tuple]], salida_png: Path) -> Path:
    img = Image.new("RGB", LIENZO, FONDO)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, LIENZO[0], 14], fill=(37, 99, 235))
    alto_total = sum(t + 26 for _, t, _, _ in lineas)
    y = (LIENZO[1] - alto_total) // 2
    for texto, tam, negrita, color in lineas:
        f = _fuente(tam, negrita)
        ancho = d.textlength(texto, font=f)
        d.text(((LIENZO[0] - ancho) / 2, y), texto, font=f, fill=color)
        y += tam + 26
    img.save(salida_png)
    return salida_png


def video_portada(png: Path, segundos: float, salida: Path) -> Path:
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-t", f"{segundos}", "-i", str(png),
                    "-vf", _filtro(), "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(salida)], check=True)
    return salida


def concatenar(partes: list[Path], salida: Path) -> Path:
    lista = salida.with_suffix(".txt")
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in partes), encoding="utf-8")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-c", "copy", "-movflags", "+faststart", str(salida)], check=True)
    lista.unlink(missing_ok=True)
    return salida


def info_video(ruta: Path) -> dict:
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(ruta)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else None
    res = re.search(r"Video: (\w+).*?, (\d{3,4})x(\d{3,4})", r.stderr)
    return {"archivo": ruta.name, "duracion_s": round(dur, 1) if dur else None,
            "tamano_mb": round(ruta.stat().st_size / 1024 ** 2, 2),
            "codec": res.group(1) if res else None,
            "resolucion": f"{res.group(2)}x{res.group(3)}" if res else None}


def borrar_cuadros(carpeta: Path) -> None:
    shutil.rmtree(carpeta, ignore_errors=True)
