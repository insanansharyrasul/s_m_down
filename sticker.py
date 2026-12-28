#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyside6>=6.8,<7"]
# ///
"""Potong video/GIF jadi MP4 512x512 untuk bahan stiker. Pakai: sticker.py [file]  |  sticker.py --test"""
import os, subprocess, sys, tempfile, threading

from PySide6.QtCore import QObject, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtQuickControls2 import QQuickStyle

QML = os.path.join(os.path.dirname(os.path.realpath(__file__)), "sticker.qml")
PREVIEW = 384

def run(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True).stdout


def crop(x, y, zoom, size):
    """x, y: posisi kotak 0..1 (0 = kiri/atas). zoom: 1 = kotak selebar mungkin."""
    s = f"'min(iw,ih)/{zoom}'"
    return f"crop={s}:{s}:'(iw-ow)*{x}':'(ih-oh)*{y}',scale={size}:{size}:flags=lanczos,setsar=1"


def duration(src):
    return float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src))


def export(src, dst, start, length, x, y, zoom):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(dst))) as tmp:
        out = os.path.join(tmp, "s.mp4")
        run("ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length), "-i", src,
            "-vf", crop(x, y, zoom, 512), "-c:v", "libx264", "-crf", "18", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
        os.replace(out, dst)  # file lama baru diganti kalau ekspor berhasil
        return os.path.getsize(dst)


def frame(src, start, x, y, zoom, size):
    vf = ["-vf", crop(x, y, zoom, size)] if size else []
    png = run("ffmpeg", "-v", "error", "-ss", str(start), "-i", src, "-frames:v", "1", *vf,
              "-f", "image2pipe", "-c:v", "png", "-")
    return QImage.fromData(png)


class Frames(QQuickImageProvider):
    """URL: image://frame/<nomor file>/<detik>/<x>/<y>/<zoom>"""

    def __init__(self, backend):
        super().__init__(QQuickImageProvider.Image)
        self.backend = backend

    def requestImage(self, url, size, requested):
        _, start, x, y, zoom = url.split("/")
        try:
            return frame(self.backend.src, float(start), float(x), float(y), float(zoom), PREVIEW)
        except subprocess.CalledProcessError:
            return QImage()


class Backend(QObject):
    loaded = Signal(float, int, int)  # durasi, lebar, tinggi
    done = Signal(bool, str)

    src = ""

    @Slot(QUrl)
    def open(self, url):
        self.load(url.toLocalFile())

    def load(self, path):
        path = os.path.abspath(path)  # nama seperti "a:b.mp4" jangan dibaca ffmpeg sebagai protokol
        try:
            total = duration(path)
            first = frame(path, 0, 0, 0, 1, 0)  # ukuran setelah rotasi otomatis ffmpeg
            if first.isNull():
                raise ValueError
        except (subprocess.CalledProcessError, ValueError):
            return self.done.emit(False, "File ini bukan video/GIF yang bisa dibaca.")
        self.src = path
        self.loaded.emit(total, first.width(), first.height())

    @Slot(result=QUrl)
    def suggestion(self):
        return QUrl.fromLocalFile(os.path.splitext(self.src)[0] + "_512.mp4")

    @Slot(QUrl, float, float, float, float, float)
    def save(self, url, start, length, x, y, zoom):
        args = (self.src, url.toLocalFile(), start, length, x, y, zoom)

        def work():
            try:
                size = export(*args)
                self.done.emit(True, f"Tersimpan: {args[1]} ({size // 1000} KB)")
            except subprocess.CalledProcessError as e:
                self.done.emit(False, e.stderr.decode(errors="replace")[-600:])
            except OSError as e:
                self.done.emit(False, str(e))

        threading.Thread(target=work).start()  # bukan daemon: ekspor selesai walau jendela ditutup


def build():
    os.environ.setdefault("QT_QPA_PLATFORM", "wayland;xcb")
    app = QGuiApplication(sys.argv[:1])
    app.setDesktopFileName("sticker")  # jadi class jendela di Hyprland
    QQuickStyle.setStyle("Material")
    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.addImageProvider("frame", Frames(backend))
    engine.setInitialProperties({"backend": backend})
    engine.load(QUrl.fromLocalFile(QML))
    if not engine.rootObjects():
        sys.exit("Gagal memuat " + QML)
    return app, engine, backend


def gui(path=None):
    app, engine, backend = build()
    if path:
        backend.load(path)
    app.exec()
    del engine  # engine harus dibongkar sebelum backend


def test():
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = os.path.join(tmp, "a.mp4"), os.path.join(tmp, "b.mp4")
        run("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=360x640:duration=2", src)
        export(src, dst, 0, 2, 0.5, 1, 1.5)
        info = run("ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                   "stream=codec_name,width,height", "-of", "csv=p=0", dst)
        assert info.strip() == b"h264,512,512", info
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        app, engine, backend = build()
        backend.load(src)
        image = Frames(backend).requestImage("1/0/0.5/0.5/1", None, None)
        assert (image.width(), image.height()) == (PREVIEW, PREVIEW)
        app.processEvents()
        assert engine.rootObjects()[0].property("ready")
        del engine
    print("OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    else:
        gui(*sys.argv[1:2])
