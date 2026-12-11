#!/usr/bin/env python3
"""
Unduhin Helper — mesin pengunduh lokal untuk halaman Unduhin (github.io).

Berjalan hanya di komputer Anda (127.0.0.1), memakai yt-dlp.
Halaman web memanggil helper ini lewat http://127.0.0.1:8899.

Jalankan:  python unduhin_helper.py
Opsi:      --port 8899  --folder "~/Downloads/Unduhin"  --origin https://namaanda.github.io
           --only   (hanya izinkan --origin + localhost; dipakai oleh skrip autostart)
"""
import argparse
import json
import os
import re
import shutil
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

VERSION = "1.1.0"
LOG_FILE = Path.home() / ".unduhin-helper.log"

# Saat berjalan tanpa jendela (pythonw / autostart) tidak ada konsol: tulis ke file log.
if sys.stdout is None or sys.stderr is None:
    _log = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _log
    sys.stderr = sys.stderr or _log

# Autostart (launchd/systemd) memakai PATH minimal; tambahkan lokasi umum ffmpeg.
for _d in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/snap/bin"):
    if os.path.isdir(_d) and _d not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + _d

try:
    import yt_dlp
except ImportError:
    print("yt-dlp belum terpasang / not installed. Run:  python -m pip install -U yt-dlp")
    sys.exit(1)

# Situs yang didukung (bagian akhir nama domain)
SITES = {
    "youtube": ["youtube.com", "youtu.be", "youtube-nocookie.com"],
    "tiktok": ["tiktok.com"],
    "instagram": ["instagram.com"],
    "vk": ["vk.com", "vk.ru", "vkvideo.ru"],
    "facebook": ["facebook.com", "fb.watch", "fb.com"],
}

HAS_FFMPEG = shutil.which("ffmpeg") is not None
JOBS = {}
JOBS_LOCK = threading.Lock()
WEB_DIR = Path(__file__).resolve().parent.parent  # folder berisi index.html


def platform_of(url):
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return None
    for name, doms in SITES.items():
        if any(host == d or host.endswith("." + d) for d in doms):
            return name
    return None


def fmt_size(n):
    if not n:
        return None
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def base_opts():
    return {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 30,
    }


def get_info(url):
    with yt_dlp.YoutubeDL(base_opts()) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get("_type") == "playlist" and info.get("entries"):
        info = next(e for e in info["entries"] if e)
    heights = set()
    best_audio = 0
    for f in info.get("formats") or []:
        if f.get("vcodec") not in (None, "none") and f.get("height"):
            # tanpa ffmpeg hanya format yang sudah berisi video+audio
            if HAS_FFMPEG or f.get("acodec") not in (None, "none"):
                heights.add(int(f["height"]))
        if f.get("acodec") not in (None, "none") and f.get("vcodec") in (None, "none"):
            best_audio = max(best_audio, f.get("abr") or 0)
    choices = [{"id": "best", "label": "Best quality"}]
    for h in sorted(heights, reverse=True):
        if h >= 144:
            choices.append({"id": f"v{h}", "label": f"Video {h}p"})
    if HAS_FFMPEG:
        choices.append({"id": "mp3", "label": "Audio only (MP3)"})
    else:
        choices.append({"id": "audio", "label": "Audio only (original)"})
    return {
        "title": info.get("title") or "video",
        "uploader": info.get("uploader") or info.get("channel") or "",
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail"),
        "platform": platform_of(url),
        "webpage_url": info.get("webpage_url") or url,
        "choices": choices,
        "ffmpeg": HAS_FFMPEG,
    }


def format_for(choice):
    if choice == "mp3" or choice == "audio":
        return "bestaudio/best"
    m = re.fullmatch(r"v(\d+)", choice or "")
    if HAS_FFMPEG:
        if m:
            h = m.group(1)
            return f"bv*[height<={h}]+ba/b[height<={h}]/b"
        return "bv*+ba/b"
    if m:
        h = m.group(1)
        return f"b[height<={h}][acodec!=none][vcodec!=none]/b"
    return "b[acodec!=none][vcodec!=none]/b"


def friendly(e):
    """Kembalikan (code, detail). UI menerjemahkan code ke bahasa yang dipilih."""
    detail = re.sub(r"\x1b\[[0-9;]*m", "", str(e)).replace("ERROR: ", "")[:400]
    low = detail.lower()
    if "sign in" in low or "login" in low or "private" in low:
        return "private", detail
    if "unsupported url" in low:
        return "unsupported", detail
    if "unable to download" in low or "http error" in low:
        return "update", detail
    return "generic", detail


def err(code, detail=""):
    return {"code": code, "error": detail or code}


def run_job(job_id, url, choice, folder):
    job = JOBS[job_id]

    def hook(d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            job.update(state="downloading",
                       percent=round(done * 100 / total, 1) if total else None,
                       speed=fmt_size(d.get("speed")) and fmt_size(d.get("speed")) + "/s",
                       eta=d.get("eta"))
        elif d.get("status") == "finished":
            job.update(state="processing", percent=100)

    opts = base_opts()
    opts.update({
        "format": format_for(choice),
        "outtmpl": str(Path(folder) / "%(title).150B [%(id)s].%(ext)s"),
        "progress_hooks": [hook],
        "restrictfilenames": False,
        "windowsfilenames": True,
    })
    if HAS_FFMPEG and choice not in ("mp3", "audio"):
        opts["merge_output_format"] = "mp4"
    if choice == "mp3" and HAS_FFMPEG:
        opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info.get("_type") == "playlist" and info.get("entries"):
                info = next(e for e in info["entries"] if e)
            path = None
            for r in info.get("requested_downloads") or []:
                path = r.get("filepath") or path
            if not path:
                path = ydl.prepare_filename(info)
            if choice == "mp3" and HAS_FFMPEG:
                path = str(Path(path).with_suffix(".mp3"))
        if not path or not os.path.exists(path):
            raise RuntimeError("Output file not found.")
        job.update(state="done", percent=100, path=path, filename=os.path.basename(path),
                   size=fmt_size(os.path.getsize(path)))
    except Exception as e:  # noqa: BLE001
        code, detail = friendly(e)
        job.update(state="error", code=code, error=detail)


class Handler(BaseHTTPRequestHandler):
    server_version = "UnduhinHelper/" + VERSION
    allowed_origins = set()
    only_listed = False

    def log_message(self, fmt, *args):
        pass

    # ---------- CORS ----------
    def _origin_ok(self):
        o = self.headers.get("Origin")
        if not o:
            return True
        if o in self.allowed_origins:
            return True
        host = urlparse(o).hostname or ""
        if host in ("localhost", "127.0.0.1"):
            return True
        return host.endswith(".github.io") and not self.only_listed

    def _cors(self):
        o = self.headers.get("Origin")
        if o and self._origin_ok():
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.send_header("Access-Control-Expose-Headers", "Content-Disposition")

    def _json(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204 if self._origin_ok() else 403)
        self._cors()
        self.end_headers()

    # ---------- GET ----------
    def do_GET(self):
        if not self._origin_ok():
            return self._json(403, err("forbidden"))
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/api/ping":
            return self._json(200, {"ok": True, "version": VERSION, "ffmpeg": HAS_FFMPEG,
                                    "yt_dlp": yt_dlp.version.__version__, "folder": self.server.folder})
        if u.path == "/api/info":
            url = (q.get("url") or [""])[0].strip()
            if not platform_of(url):
                return self._json(400, err("bad_link"))
            try:
                return self._json(200, get_info(url))
            except Exception as e:  # noqa: BLE001
                return self._json(422, err(*friendly(e)))
        if u.path == "/api/progress":
            j = JOBS.get((q.get("id") or [""])[0])
            if not j:
                return self._json(404, err("no_job"))
            return self._json(200, {k: v for k, v in j.items() if k != "path"})
        if u.path == "/api/file":
            j = JOBS.get((q.get("id") or [""])[0])
            if not j or j.get("state") != "done":
                return self._json(404, err("not_ready"))
            p = j["path"]
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(os.path.getsize(p)))
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(os.path.basename(p)))
            self.end_headers()
            with open(p, "rb") as fh:
                shutil.copyfileobj(fh, self.wfile, 1024 * 256)
            return None
        # Halaman UI juga disajikan helper (cadangan jika browser memblokir github.io -> localhost)
        return self._static(u.path)

    def _static(self, path):
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        f = (WEB_DIR / rel).resolve()
        inside = WEB_DIR in f.parents
        if not inside or not f.is_file() or f.suffix not in (".html", ".css", ".js", ".svg") \
                or (WEB_DIR / "helper") in f.parents:
            return self._json(404, err("not_found"))
        ctype = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "application/javascript",
                 ".svg": "image/svg+xml"}.get(f.suffix, "application/octet-stream")
        data = f.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        return None

    # ---------- POST ----------
    def do_POST(self):
        if not self._origin_ok():
            return self._json(403, err("forbidden"))
        if urlparse(self.path).path != "/api/download":
            return self._json(404, err("not_found"))
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._json(400, err("bad_request"))
        url = str(body.get("url", "")).strip()
        choice = str(body.get("choice", "best"))
        if not platform_of(url):
            return self._json(400, err("bad_link"))
        if not re.fullmatch(r"best|mp3|audio|v\d{3,4}", choice):
            return self._json(400, err("bad_choice"))
        job_id = uuid.uuid4().hex[:12]
        with JOBS_LOCK:
            JOBS[job_id] = {"id": job_id, "state": "starting", "percent": 0, "created": time.time()}
        threading.Thread(target=run_job, args=(job_id, url, choice, self.server.folder), daemon=True).start()
        return self._json(200, {"id": job_id})


def main():
    ap = argparse.ArgumentParser(description="Unduhin Helper")
    ap.add_argument("--port", type=int, default=8899)
    ap.add_argument("--folder", default=str(Path.home() / "Downloads" / "Unduhin"))
    ap.add_argument("--origin", action="append", default=[], help="Origin halaman tambahan yang diizinkan")
    ap.add_argument("--only", action="store_true", help="Hanya izinkan --origin dan localhost (bukan semua *.github.io)")
    a = ap.parse_args()
    folder = os.path.expanduser(a.folder)
    os.makedirs(folder, exist_ok=True)
    # terima juga alamat lengkap (https://nama.github.io/unduhin/) -> https://nama.github.io
    Handler.allowed_origins = set()
    for o in a.origin:
        o = o.strip()
        if "://" not in o:
            o = "https://" + o
        pu = urlparse(o)
        if pu.scheme and pu.netloc:
            Handler.allowed_origins.add(f"{pu.scheme}://{pu.netloc}".lower())
    Handler.only_listed = a.only and bool(a.origin)
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    except OSError:
        print(f"Port {a.port} sudah dipakai — helper mungkin sudah berjalan. / Port in use — helper is probably already running.")
        return
    srv.folder = folder
    print(f"Unduhin Helper {VERSION} berjalan / running at http://127.0.0.1:{a.port}")
    print(f"yt-dlp {yt_dlp.version.__version__} · ffmpeg: {'ada / found' if HAS_FFMPEG else 'TIDAK ADA / NOT FOUND (kualitas & MP3 terbatas / limited quality & no MP3)'}")
    print(f"Folder unduhan / Download folder: {folder}")
    print("Halaman yang diizinkan / Allowed pages: " + (", ".join(sorted(Handler.allowed_origins)) if Handler.only_listed else "*.github.io, localhost" + (", " + ", ".join(sorted(Handler.allowed_origins)) if Handler.allowed_origins else "")))
    print("Biarkan jendela ini terbuka. Ctrl+C untuk berhenti. / Keep this window open. Press Ctrl+C to stop.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nHelper dihentikan / stopped.")


if __name__ == "__main__":
    main()
