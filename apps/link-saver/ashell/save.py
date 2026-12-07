#!/usr/bin/env python3
"""링크 저장 — a-Shell(아이폰·아이패드)용. 내 폰 인터넷으로 받으므로 유튜브 봇 차단에 덜 걸린다.

사용:
  save.py                      클립보드의 링크를 영상으로 저장
  save.py 링크                  영상(MP4, 최고 화질)
  save.py 링크 audio            음원(MP3, ffmpeg 없으면 M4A)
  save.py 링크 video 720        화질 지정 (2160/1080/720/480/360)
  save.py 링크 audio m4a        음원 형식 지정
  save.py 링크 video best list  재생목록 전체
  save.py update               yt-dlp 최신으로 업데이트
저장 위치: 파일 앱 → a-Shell → 링크저장
"""
import os, re, shutil, subprocess, sys, time
from pathlib import Path

HOME = Path.home() / "Documents"
OUT = HOME / "링크저장"
STAMP = HOME / ".yt-dlp-updated"


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)


def ensure_ytdlp(force=False):
    old = not STAMP.exists() or time.time() - STAMP.stat().st_mtime > 7 * 86400
    try:
        import yt_dlp  # noqa: F401
        if not (force or old):
            return
    except ImportError:
        pass
    print("yt-dlp 설치/업데이트 중… (처음 한 번은 1~2분)")
    r = sh(f"{sys.executable} -m pip install -U yt-dlp" if sys.executable else "pip install -U yt-dlp")
    if r.returncode:
        r = sh("pip install -U yt-dlp")
    if r.returncode:
        print(r.stdout[-500:], r.stderr[-500:]); sys.exit("yt-dlp 설치 실패: 인터넷 연결을 확인하세요")
    STAMP.write_text(str(time.time()))


def clipboard():
    for c in ("pbpaste",):
        r = sh(c)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    return ""


def main(argv):
    if argv[:1] == ["update"]:
        ensure_ytdlp(force=True); print("업데이트 완료"); return 0
    ensure_ytdlp()
    import yt_dlp

    text = " ".join(argv) if argv else clipboard()
    urls = re.findall(r"https?://[^\s<>\"']+", text)
    if not urls:
        print(__doc__); return 1
    words = [w.lower() for w in argv if not w.startswith("http")]
    kind = "audio" if any(w in ("audio", "a", "음원", "mp3", "m4a") for w in words) else "video"
    q = next((w for w in words if w in ("2160", "1440", "1080", "720", "480", "360")), "best")
    afmt = "m4a" if "m4a" in words else "mp3"
    playlist = any(w in ("list", "playlist", "전체") for w in words)
    ff = bool(shutil.which("ffmpeg"))
    OUT.mkdir(parents=True, exist_ok=True)

    def opts(client=None):
        o = {"outtmpl": str(OUT / "%(title).120B%(playlist_index& - {}|)s.%(ext)s"), "windowsfilenames": True,
             "noplaylist": not playlist, "retries": 5, "fragment_retries": 5, "continuedl": True,
             "concurrent_fragment_downloads": 4}
        if not playlist:
            o["playlist_items"] = "1"
        cookies = HOME / "cookies.txt"
        if cookies.exists():
            o["cookiefile"] = str(cookies)
        if client:
            o["extractor_args"] = {"youtube": {"player_client": client.split(",")}}
        if kind == "audio":
            if ff:
                o["format"] = "bestaudio/best"
                o["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": afmt, "preferredquality": "0"},
                                       {"key": "FFmpegMetadata"}]
            else:  # 변환 없이 아이폰에서 바로 재생되는 M4A
                o["format"] = "bestaudio[ext=m4a]/bestaudio[ext=mp4]/bestaudio/best"
        else:
            h = "" if q == "best" else f"[height<={q}]"
            o["format_sort"] = (["res:" + q] if q != "best" else []) + ["vcodec:h264", "acodec:aac", "ext:mp4:m4a"]
            if ff:
                o["format"] = f"bv*{h}+ba/b{h}/bv*+ba/b"
                o["merge_output_format"] = "mp4"
            else:  # 합치기 없이 받을 수 있는 단일 MP4
                o["format"] = f"b{h}[ext=mp4]/b{h}/b"
        return o

    ok = 0
    for u in urls:
        yt = re.search(r"youtu\.?be", u)
        for client in ([None, "tv,web_safari", "mweb", "android_vr", "ios"] if yt else [None]):
            try:
                with yt_dlp.YoutubeDL(opts(client)) as y:
                    info = y.extract_info(u, download=True)
                print(f"\n저장 완료: {(info or {}).get('title', u)}"); ok += 1; break
            except Exception as e:
                last = str(e)
        else:
            print(f"\n실패: {u}\n  {last[:300]}")
            if re.search(r"Sign in|not a bot|login", last, re.I):
                print("  → 로그인이 필요한 영상입니다. Documents 폴더에 cookies.txt를 두면 됩니다.")
            elif re.search(r"Unsupported URL", last):
                print("  → 지원하지 않는 사이트이거나 링크가 잘못되었습니다.")
            else:
                print("  → 'save.py update'로 엔진을 최신으로 올린 뒤 다시 해 보세요.")
    print(f"\n위치: 파일 앱 → a-Shell → 링크저장  ({ok}/{len(urls)} 성공)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
