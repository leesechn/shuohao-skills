#!/usr/bin/env python3
"""링크 저장소 — 링크를 붙여넣으면 음원(MP3/M4A)·영상(MP4)으로 저장하는 개인용 웹앱.

실행:  pip install -U yt-dlp   →   python3 app.py   →   브라우저에서 http://localhost:8080
옵션(환경변수):
  PORT=8080            포트
  HOST=0.0.0.0         같은 Wi-Fi의 휴대폰에서 접속하려면 0.0.0.0
  SAVE_DIR=./downloads 저장 폴더
  APP_KEY=비밀번호      인터넷에 열어둘 때 접속 비밀번호 (강력 권장)
같은 폴더에 cookies.txt(Netscape 형식)가 있으면 로그인이 필요한 영상에 사용합니다.
"""
import json, mimetypes, os, re, shutil, threading, time, uuid, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

try:
    import yt_dlp
except ImportError:  # 안내 후 종료
    raise SystemExit("yt-dlp가 없습니다. 먼저 실행하세요:  pip install -U yt-dlp")

ROOT = Path(__file__).resolve().parent
SAVE = Path(os.environ.get("SAVE_DIR", ROOT / "downloads")).resolve()
SAVE.mkdir(parents=True, exist_ok=True)
KEY = os.environ.get("APP_KEY", "")
FFMPEG = bool(shutil.which("ffmpeg"))
COOKIES = ROOT / "cookies.txt"
MEDIA_EXT = {".mp3", ".m4a", ".aac", ".opus", ".ogg", ".wav", ".flac", ".mp4", ".webm", ".mkv", ".mov"}
JOBS, LOCK = {}, threading.Lock()


def build_opts(job):
    kind, q, afmt = job["kind"], job["quality"], job["afmt"]
    hook = lambda d: progress(job, d)
    o = {
        "outtmpl": str(SAVE / "%(title).140B%(playlist_index& - {}|)s.%(ext)s"),
        "noplaylist": not job["playlist"],
        **({} if job["playlist"] else {"playlist_items": "1"}),
        "progress_hooks": [hook],
        "postprocessor_hooks": [lambda d: post(job, d)],
        "quiet": True, "no_warnings": True, "noprogress": True,
        "windowsfilenames": True, "retries": 5, "fragment_retries": 5,
        "concurrent_fragment_downloads": 4,
    }
    if COOKIES.exists():
        o["cookiefile"] = str(COOKIES)
    if kind == "audio":
        if FFMPEG:
            o["format"] = "bestaudio/best"
            pp = [{"key": "FFmpegExtractAudio", "preferredcodec": afmt, "preferredquality": "0"},
                  {"key": "FFmpegMetadata"}]
            o["writethumbnail"] = True
            pp.append({"key": "EmbedThumbnail"})
            o["postprocessors"] = pp
        else:  # 변환 없이 바로 재생되는 M4A 우선
            o["format"] = "bestaudio[ext=m4a]/bestaudio[ext=mp3]/bestaudio/best"
    else:
        h = "" if q == "best" else f"[height<={q}]"
        # 아이폰에서 바로 재생되도록 H.264 + AAC + MP4 우선
        o["format_sort"] = (["res:" + q] if q != "best" else []) + ["vcodec:h264", "acodec:aac", "ext:mp4:m4a"]
        if FFMPEG:
            o["format"] = f"bv*{h}+ba/b{h}/bv*+ba/b"
            o["merge_output_format"] = "mp4"
            o["postprocessors"] = [{"key": "FFmpegMetadata"}]
        else:  # 합치기 없이 받을 수 있는 단일 파일
            o["format"] = f"b{h}[acodec!=none][vcodec!=none]/b"
    return o


def progress(job, d):
    with LOCK:
        if d["status"] == "downloading":
            tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            job.update(state="받는 중", done=d.get("downloaded_bytes", 0), total=tot,
                       speed=d.get("speed") or 0, eta=d.get("eta") or 0,
                       item=Path(d.get("filename", "")).name)
            info = d.get("info_dict") or {}
            if info.get("playlist_count"):
                job["pl"] = f'{info.get("playlist_index") or "?"}/{info["playlist_count"]}'
        elif d["status"] == "finished":
            job.update(state="정리 중", done=job.get("total", 0))


def post(job, d):
    if d.get("status") == "started":
        with LOCK:
            job["state"] = {"FFmpegExtractAudio": "음원 변환 중", "Merger": "영상·소리 합치는 중",
                            "EmbedThumbnail": "표지 넣는 중"}.get(d.get("postprocessor"), "정리 중")


def run(job):
    try:
        with yt_dlp.YoutubeDL(build_opts(job)) as y:
            info = y.extract_info(job["url"], download=True)
        with LOCK:
            job.update(state="완료", title=(info or {}).get("title") or job["url"], end=time.time())
    except Exception as e:  # 사용자에게 보여줄 짧은 이유
        msg = re.sub(r"\x1b\[[0-9;]*m", "", str(e)).replace("ERROR: ", "")
        hint = ""
        if re.search(r"Sign in|confirm you|bot|login|cookies|401|403", msg, re.I):
            hint = " → 로그인·봇 확인이 필요한 링크입니다. 브라우저 쿠키를 cookies.txt로 저장해 같은 폴더에 두세요."
        elif re.search(r"Unsupported URL", msg, re.I):
            hint = " → 이 사이트는 지원하지 않거나 링크가 잘못되었습니다."
        elif re.search(r"DRM", msg, re.I):
            hint = " → DRM으로 보호된 콘텐츠라 저장할 수 없습니다."
        with LOCK:
            job.update(state="실패", error=msg[:400] + hint, end=time.time())


def list_files():
    out = []
    for p in SAVE.iterdir():
        if p.is_file() and p.suffix.lower() in MEDIA_EXT and not p.name.startswith("."):
            st = p.stat()
            out.append({"name": p.name, "size": st.st_size, "mtime": st.st_mtime,
                        "kind": "audio" if p.suffix.lower() in {".mp3", ".m4a", ".aac", ".opus", ".ogg", ".wav", ".flac"} else "video"})
    return sorted(out, key=lambda x: -x["mtime"])


def safe_path(name):
    p = (SAVE / urllib.parse.unquote(name)).resolve()
    if p.parent != SAVE or not p.is_file():
        return None
    return p


class H(BaseHTTPRequestHandler):
    server_version = "LinkSaver/1.0"

    def log_message(self, *a):
        pass

    def authed(self, qs):
        if not KEY:
            return True
        return self.headers.get("X-Key") == KEY or qs.get("key", [""])[0] == KEY

    def send_json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            b = (ROOT / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            return self.wfile.write(b)
        if not self.authed(qs):
            return self.send_json({"error": "key"}, 401)
        if u.path == "/api/state":
            with LOCK:
                jobs = sorted(JOBS.values(), key=lambda j: -j["start"])[:50]
                jobs = [dict(j) for j in jobs]
            return self.send_json({"jobs": jobs, "files": list_files(), "ffmpeg": FFMPEG,
                                   "free": shutil.disk_usage(SAVE).free, "cookies": COOKIES.exists()})
        if u.path.startswith("/files/"):
            p = safe_path(u.path[7:])
            if not p:
                return self.send_json({"error": "없는 파일"}, 404)
            return self.send_file(p, "dl" in qs)
        self.send_json({"error": "없는 주소"}, 404)

    def send_file(self, p, attach):
        size = p.stat().st_size
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if p.suffix.lower() == ".m4a":
            ctype = "audio/mp4"
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)", rng or "")
        if m and (m.group(1) or m.group(2)):  # 아이폰 사파리는 Range 응답이 있어야 재생됨
            if m.group(1):
                start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2)))
            end = min(end, size - 1)
            if start > end:
                self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.end_headers(); return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if attach:
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(p.name))
        self.end_headers()
        with open(p, "rb") as f:
            f.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    chunk = f.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if not self.authed(qs):
            return self.send_json({"error": "key"}, 401)
        if u.path != "/api/jobs":
            return self.send_json({"error": "없는 주소"}, 404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 2) or b"{}")
        except Exception:
            return self.send_json({"error": "잘못된 요청"}, 400)
        urls = re.findall(r"https?://\S+", str(body.get("url", "")))
        if not urls:
            return self.send_json({"error": "http(s)로 시작하는 링크를 넣어주세요"}, 400)
        kind = "audio" if body.get("kind") == "audio" else "video"
        q = str(body.get("quality", "best"))
        q = q if q in {"best", "2160", "1440", "1080", "720", "480", "360"} else "best"
        afmt = "m4a" if body.get("afmt") == "m4a" else "mp3"
        ids = []
        for link in urls[:50]:  # 여러 링크를 한 번에 붙여넣어도 됨
            j = {"id": uuid.uuid4().hex[:10], "url": link.rstrip(").,>\"'"), "kind": kind, "quality": q,
                 "afmt": afmt, "playlist": bool(body.get("playlist")), "state": "대기", "done": 0,
                 "total": 0, "speed": 0, "eta": 0, "start": time.time(), "title": "", "error": ""}
            with LOCK:
                JOBS[j["id"]] = j
            threading.Thread(target=run, args=(j,), daemon=True).start()
            ids.append(j["id"])
        self.send_json({"ids": ids})

    def do_DELETE(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if not self.authed(qs):
            return self.send_json({"error": "key"}, 401)
        if u.path.startswith("/api/files/"):
            p = safe_path(u.path[11:])
            if not p:
                return self.send_json({"error": "없는 파일"}, 404)
            p.unlink()
            return self.send_json({"ok": True})
        if u.path == "/api/jobs":
            with LOCK:
                for k in [k for k, j in JOBS.items() if j["state"] in ("완료", "실패")]:
                    del JOBS[k]
            return self.send_json({"ok": True})
        self.send_json({"error": "없는 주소"}, 404)


if __name__ == "__main__":
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8080"))
    print(f"링크 저장소 실행 중 → http://{'localhost' if host in ('127.0.0.1', '0.0.0.0') else host}:{port}")
    print(f"저장 폴더: {SAVE}  ·  ffmpeg: {'있음' if FFMPEG else '없음(MP3 변환·고화질 합치기 대신 M4A·단일 MP4로 받음)'}")
    if host == "0.0.0.0" and not KEY:
        print("주의: 외부 접속이 열려 있는데 APP_KEY가 없습니다. 같은 네트워크의 누구나 쓸 수 있습니다.")
    ThreadingHTTPServer((host, port), H).serve_forever()
