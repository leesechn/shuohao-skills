#!/usr/bin/env python3
"""GitHub Actions에서 링크를 받아 out/ 폴더에 영상·음원을 저장한다.

입력(환경변수): EVENT, TITLE, BODY (이슈) 또는 IN_URL, IN_KIND, IN_Q, IN_PL (수동 실행)
출력: out/ 안의 파일, $GITHUB_OUTPUT 의 files·title·error
"""
import json, os, re, shutil, sys
from pathlib import Path
import urllib.request
import yt_dlp

UA = {"User-Agent": "link-saver/1.0", "Accept": "application/json", "Content-Type": "application/json"}


def http(url, data=None, timeout=40):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


KNOWN = ["https://cobalt-api.meowing.de/", "https://cobalt-backend.canine.tools/", "https://capi.3kh0.net/",
         "https://cobalt-api.kwiatekmiki.com/", "https://cobalt-7.kwiatekmiki.com/", "https://downloadapi.stuff.solutions/",
         "https://co.eepy.today/", "https://cobaltapi.cjs.nz/", "https://cobaltapi.squair.xyz/",
         "https://api.cobalt.liubquanti.click/", "https://cobalt.255x.ru/", "https://dl.khub.ky/"]


def cobalt_hosts():
    """공개 cobalt 서버 목록 (instances.cobalt.best). 인증이 필요 없는 곳만."""
    try:
        data = http("https://instances.cobalt.best/api/instances.json")
    except Exception as e:
        print("::warning::cobalt 목록 실패, 기본 목록 사용: " + str(e)[:120]); data = []
    items = data if isinstance(data, list) else data.get("instances") or data.get("data") or []
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        host = it.get("api") or it.get("url") or it.get("api_url") or ""
        sv = it.get("services") or {}
        yt = sv.get("youtube") if isinstance(sv, dict) else None
        if not host or yt is False or it.get("online") is False:
            continue
        if (it.get("info") or {}).get("auth") or it.get("auth") or it.get("turnstile"):
            continue
        out.append((("https://" + host) if not host.startswith("http") else host).rstrip("/") + "/")
    for h in KNOWN:
        if h not in out:
            out.append(h)
    print(f"cobalt 후보 {len(out)}곳 (예: {items[:1]})"[:400])
    return out[:25]


LOG = []
_print = print
def print(*a, **k):  # noqa: A001  — cobalt 결과를 모아 한 줄 주석으로 남김
    t = " ".join(str(x) for x in a)
    if t.startswith("cobalt "):
        m = re.search(r'"code":"([^"]+)"', t)
        LOG.append(t[7:60].split(":")[0] + ":" + t[7:].split(":", 1)[0][-30:] + " " + (m.group(1) if m else t[-50:]))
    _print(*a, **k)


def cobalt(u, kind, q):
    body = {"url": u, "filenameStyle": "basic"}
    if kind == "audio":
        body.update(downloadMode="audio", audioFormat="m4a" if q == "m4a" else "mp3", audioBitrate="320")
    else:
        body.update(videoQuality="max" if q in ("best", "", None) else q, youtubeVideoCodec="h264")
    for host in cobalt_hosts():
        try:
            r = http(host, body, timeout=25)
            if r.get("status") not in ("tunnel", "redirect") or not r.get("url"):
                print(f"cobalt {host}: {str(r)[:160]}"); continue
            name = re.sub(r'[\\/:*?"<>|]', "_", r.get("filename") or "download")[:150]
            req = urllib.request.Request(r["url"], headers={"User-Agent": "link-saver/1.0"})
            with urllib.request.urlopen(req, timeout=600) as src, open(OUT / name, "wb") as f:
                shutil.copyfileobj(src, f, 1 << 20)
            if (OUT / name).stat().st_size < 1024:
                (OUT / name).unlink(); continue
            print(f"OK cobalt {host} -> {name}"); return name
        except Exception as e:
            extra = ""
            try:
                extra = e.read().decode()[:160]
            except Exception:
                pass
            print(f"cobalt {host}: {str(e)[:100]} {extra}")
    _print("::error::cobalt 결과 | " + " || ".join(LOG)[:3000])
    return None

OUT = Path("out"); OUT.mkdir(exist_ok=True)


def parse():
    if os.environ.get("EVENT") == "issues":
        text = os.environ.get("TITLE", "") + "\n" + os.environ.get("BODY", "")
        get = lambda k, d: (re.search(rf"^{k}\s*:\s*(\S+)", text, re.M | re.I) or [None, d])[1]
        urls = re.findall(r"https?://[^\s<>\"')]+", text)
        return urls, get("kind", "video"), get("quality", "best"), get("playlist", "no") == "yes"
    return (re.findall(r"https?://[^\s<>\"')]+", os.environ.get("IN_URL", "")),
            os.environ.get("IN_KIND", "video"), os.environ.get("IN_Q", "best"), os.environ.get("IN_PL") == "true")


def opts(kind, q, playlist):
    o = {"outtmpl": str(OUT / "%(title).120B%(playlist_index& - {}|)s.%(ext)s"), "windowsfilenames": True,
         "noplaylist": not playlist, "retries": 5, "fragment_retries": 5, "concurrent_fragment_downloads": 4,
         "quiet": True, "no_warnings": True, "noprogress": True}
    if not playlist:
        o["playlist_items"] = "1"
    if Path("cookies.txt").exists():
        o["cookiefile"] = "cookies.txt"
    ff = bool(shutil.which("ffmpeg"))
    if kind == "audio":
        afmt = "m4a" if q == "m4a" else "mp3"
        o["format"] = "bestaudio/best"
        if ff:
            o["writethumbnail"] = True
            o["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": afmt, "preferredquality": "0"},
                                   {"key": "FFmpegMetadata"}, {"key": "EmbedThumbnail"}]
    else:
        q = q if q in {"best", "2160", "1440", "1080", "720", "480", "360"} else "best"
        h = "" if q == "best" else f"[height<={q}]"
        o["format_sort"] = (["res:" + q] if q != "best" else []) + ["vcodec:h264", "acodec:aac", "ext:mp4:m4a"]
        o["format"] = f"bv*{h}+ba/b{h}/bv*+ba/b"
        o["merge_output_format"] = "mp4"
    return o


def out(k, v):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a", encoding="utf-8") as f:
            f.write(f"{k}<<__EOF__\n{v}\n__EOF__\n")


def main():
    urls, kind, q, pl = parse()
    if not urls:
        out("error", "링크를 찾지 못했습니다."); print("no url"); return 1
    titles, errors = [], []
    for u in urls[:20]:
        yt = re.search(r"youtu\.?be", u)
        clients = [None, "tv,web_safari", "mweb", "android_vr", "ios"] if yt else [None]
        last = None
        for cl in clients:  # 유튜브는 접속 방식(client)을 바꿔 가며 재시도
            o = opts(kind, q, pl)
            if cl:
                o["extractor_args"] = {"youtube": {"player_client": cl.split(",")}}
            try:
                with yt_dlp.YoutubeDL(o) as y:
                    info = y.extract_info(u, download=True)
                    titles.append((info or {}).get("title") or u)
                print(f"OK client={cl}"); last = None; break
            except Exception as e:
                last = e
                print(f"::warning::client={cl}: " + re.sub(r"\s+", " ", str(e))[:300])
        if last and yt:
            name = cobalt(u, kind, q)
            if name:
                titles.append(Path(name).stem); last = None
        if last:
            e = last
            msg = re.sub(r"\x1b\[[0-9;]*m", "", str(e)).replace("ERROR: ", "")[:300]
            print("::error::" + re.sub(r"\s+", " ", msg))
            if re.search(r"Sign in|not a bot|login|cookies", msg, re.I):
                msg += " (로그인·봇 확인 필요: 저장소 Secrets에 YT_COOKIES를 넣으면 해결됩니다)"
            errors.append(f"{u}: {msg}")
    files = [p for p in OUT.iterdir() if p.is_file() and p.suffix not in {".webp", ".jpg", ".png", ".part"}]
    for p in OUT.iterdir():
        if p not in files:
            p.unlink()
    out("files", json.dumps([{"name": p.name, "size": p.stat().st_size} for p in files], ensure_ascii=False))
    out("title", " / ".join(titles)[:200])
    out("error", "\n".join(errors))
    print("files:", [p.name for p in files]); print("errors:", errors)
    return 0 if files else 1


if __name__ == "__main__":
    sys.exit(main())
