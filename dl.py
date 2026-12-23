#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["textual>=8", "yt-dlp[default,deno,curl-cffi]>=2026.12.12"]
# ///
"""TUI untuk mengunduh video/MP3 dari YouTube, Instagram, TikTok, dan X. Jalankan: uv run dl.py"""

import sys
from pathlib import Path

from textual import events, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.widgets import Button, Footer, Header, Input, Label, ProgressBar, Select, Static
from textual.widgets._select import SelectOverlay
from textual.worker import get_current_worker
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadCancelled

FORMATS = [("Video (MP4)", "video"), ("Audio (MP3)", "audio")]
SIZES = [("Terbaik", 0)] + [(f"{h}p", h) for h in (2160, 1440, 1080, 720, 480, 360)]
BITRATES = [(f"{k} kbps", k) for k in (320, 256, 192, 128)]
BROWSERS = [("Tanpa", ""), ("Firefox", "firefox"), ("Chrome", "chrome"), ("Brave", "brave")]


def build_opts(kind: str, height: int, bitrate: int, browser: str, folder: str) -> dict:
    """Ubah pilihan dropdown menjadi opsi yt-dlp."""
    # Ukuran/bitrate masuk nama file supaya unduhan ulang dengan pilihan lain tidak dilewati.
    tag = f"{bitrate}k" if kind == "audio" else "%(height|)sp"
    opts = {
        "outtmpl": str(Path(folder).expanduser() / f"%(title).80B [%(id)s] {tag}.%(ext)s"),
        "noplaylist": True,
        "playlist_items": "1",  # satu URL satu unduhan
        "quiet": True,
        "noprogress": True,
        "color": "never",
    }
    if kind == "audio":
        opts["format"] = "ba/b"
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": str(bitrate)}
        ]
    else:
        opts["format"] = "bv*+ba/b"
        # res:N = terbesar yang <= N; kalau tidak ada, yang terkecil di atasnya.
        opts["format_sort"] = [f"res:{height}" if height else "res", "ext:mp4:m4a"]
        opts["merge_output_format"] = "mp4"
        opts["postprocessors"] = [{"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}]
    if browser:
        opts["cookiesfrombrowser"] = (browser,)
    return opts


class Quiet:
    """Logger yt-dlp: jangan menulis ke terminal karena akan merusak tampilan."""

    def __init__(self):
        self.warnings: list[str] = []

    def debug(self, msg):
        pass

    info = error = debug  # error sudah ditangkap lewat exception

    def warning(self, msg):
        self.warnings.append(msg)


class VimInput(Input):
    """Input dengan mode vim: NORMAL (hjkl navigasi) dan INSERT (mengetik)."""

    BINDINGS = [Binding("escape", "normal", "Normal")]
    editing = False

    def set_editing(self, editing: bool) -> None:
        self.editing = editing
        self.app.sub_title = "INSERT" if editing else "NORMAL"

    def check_consume_key(self, key: str, character: str | None) -> bool:
        return self.editing and super().check_consume_key(key, character)

    async def _on_key(self, event: events.Key) -> None:
        if not self.editing and event.is_printable:
            event.prevent_default()  # jangan diketik; biarkan jadi tombol navigasi

    def action_normal(self) -> None:
        self.set_editing(False)

    def on_click(self) -> None:
        self.set_editing(True)

    def on_blur(self) -> None:
        self.set_editing(False)


class VerticalForm(VerticalScroll, can_focus=False):
    """Wadah form yang tidak ikut kebagian fokus saat j/k."""


class Downloader(App):
    TITLE = "All Downloader"
    BINDINGS = [
        ("j", "down", "Turun"),
        ("k", "up", "Naik"),
        ("l", "open", "Pilih"),
        ("h", "back", "Tutup"),
        ("i", "insert", "Ketik"),
        ("ctrl+q", "quit", "Keluar"),
    ]
    CSS = """
    VerticalForm { padding: 0 2; }
    Label { margin-top: 1; }
    Button { margin: 1 0; }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalForm():
            yield Label("URL (YouTube, Instagram, TikTok, X)")
            yield VimInput(placeholder="https://...", id="url")
            yield Label("Format")
            yield Select(FORMATS, value="video", allow_blank=False, type_to_search=False, id="kind")
            yield Label("Ukuran video")
            yield Select(SIZES, value=720, allow_blank=False, type_to_search=False, id="height")
            yield Label("Kualitas audio (MP3)")
            yield Select(BITRATES, value=192, allow_blank=False, type_to_search=False, id="bitrate", disabled=True)
            yield Label("Cookies dari browser (kalau situs meminta login)")
            yield Select(BROWSERS, value="", allow_blank=False, type_to_search=False, id="browser")
            yield Label("Folder tujuan")
            yield VimInput(value="~/Downloads", id="folder")
            yield Button("Download", variant="primary", id="go")
            yield ProgressBar(total=100, show_eta=False)
            yield Static(id="status", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        url = self.query_one("#url", VimInput)
        url.focus()
        url.set_editing(True)  # langsung bisa tempel/ketik URL

    def action_down(self) -> None:
        if isinstance(self.focused, SelectOverlay):
            self.focused.action_cursor_down()
        else:
            self.screen.focus_next()

    def action_up(self) -> None:
        if isinstance(self.focused, SelectOverlay):
            self.focused.action_cursor_up()
        else:
            self.screen.focus_previous()

    def action_open(self) -> None:
        widget = self.focused
        if isinstance(widget, SelectOverlay):
            widget.action_select()
        elif isinstance(widget, Select):
            widget.action_show_overlay()
        elif isinstance(widget, VimInput):
            widget.set_editing(True)
        elif isinstance(widget, Button):
            widget.press()

    def action_back(self) -> None:
        if isinstance(self.focused, SelectOverlay):
            self.focused.action_dismiss()

    def action_insert(self) -> None:
        if isinstance(self.focused, VimInput):
            self.focused.set_editing(True)

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "kind":
            audio = event.value == "audio"
            self.query_one("#height").disabled = audio
            self.query_one("#bitrate").disabled = not audio

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.input.set_editing(False)
        self.start()

    def on_button_pressed(self) -> None:
        self.start()

    def start(self) -> None:
        button = self.query_one("#go", Button)
        if button.disabled:
            return
        url = self.query_one("#url", Input).value.strip()
        folder = self.query_one("#folder", Input).value.strip()
        if not url.startswith(("http://", "https://")):
            return self.status("URL harus diawali http:// atau https://")
        if not folder:
            return self.status("Folder tujuan belum diisi.")
        opts = build_opts(
            *(self.query_one(f"#{i}", Select).value for i in ("kind", "height", "bitrate", "browser")),
            folder,
        )
        button.disabled = True
        self.query_one(ProgressBar).update(progress=0)
        self.status("Mengambil info...")
        self.download(url, opts)

    def status(self, text: str) -> None:
        self.query_one("#status", Static).update(text)

    @work(thread=True)
    def download(self, url: str, opts: dict) -> None:
        worker = get_current_worker()
        log = Quiet()
        saved: list[str] = []

        def progress(d):
            if worker.is_cancelled:
                raise DownloadCancelled()
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if d["status"] == "downloading" and total:
                percent = min(100, d.get("downloaded_bytes", 0) * 100 / total)
                self.call_from_thread(self.query_one(ProgressBar).update, progress=percent)
                self.call_from_thread(self.status, "Mengunduh...")
            elif d["status"] == "finished":
                self.call_from_thread(self.status, "Memproses dengan ffmpeg...")

        opts |= {"logger": log, "progress_hooks": [progress], "post_hooks": [saved.append]}
        try:
            with YoutubeDL(opts) as ydl:
                ydl.download([url])
            if saved:
                message = f"Selesai: {saved[-1]}"
                self.call_from_thread(self.query_one(ProgressBar).update, progress=100)
            else:
                message = "\n".join(["Tidak ada file yang diunduh.", *log.warnings])
        except Exception as e:  # batas terluar: tampilkan error apa pun, jangan sampai TUI mati
            message = "\n".join([f"Gagal: {e}", *log.warnings])
        if not worker.is_cancelled:
            self.call_from_thread(self.status, message)
            self.call_from_thread(setattr, self.query_one("#go"), "disabled", False)


def selftest() -> None:
    video = build_opts("video", 720, 192, "", "/tmp")
    assert video["format_sort"][0] == "res:720" and "cookiesfrombrowser" not in video
    assert build_opts("video", 0, 192, "", "/tmp")["format_sort"][0] == "res"
    audio = build_opts("audio", 720, 320, "firefox", "~/x")
    assert audio["postprocessors"][0]["preferredquality"] == "320"
    assert audio["cookiesfrombrowser"] == ("firefox",) and "~" not in audio["outtmpl"]
    with YoutubeDL(video), YoutubeDL(audio | {"cookiesfrombrowser": None}):
        pass  # yt-dlp menerima opsinya
    print("selftest OK")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else Downloader().run()
