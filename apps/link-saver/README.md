# 링크 저장소

링크를 붙여넣으면 **영상(MP4)** 또는 **음원(MP3/M4A)** 파일로 저장하는 개인용 웹앱입니다.
다운로드 엔진은 [yt-dlp](https://github.com/yt-dlp/yt-dlp)이고, 유튜브·인스타그램·틱톡·X·사운드클라우드·비메오·archive.org 등 [yt-dlp가 지원하는 사이트](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)에서 쓸 수 있습니다.

## 1안: 설치 없이 웹 주소로 쓰기

`https://leesechn.github.io/shuohao-skills/link/` 를 열고 링크를 붙여넣은 뒤 저장 → GitHub 창에서 Create를 누르면 됩니다.
GitHub 서버가 대신 받고, 1~3분 뒤 같은 화면에 ‘파일 받기’ 버튼이 생깁니다(24시간 보관).

- archive.org 등은 바로 됩니다(자동 점검 통과).
- **유튜브는 GitHub 서버 IP를 봇으로 막습니다.** 저장소 Settings → Secrets → Actions에 `YT_COOKIES`(cookies.txt 내용)를 넣으면 풀립니다. 쿠키가 없으면 2안(a-Shell)이나 3안(단축어)을 쓰세요. 이 둘은 내 폰 IP로 받아서 막히지 않습니다.

## 기능

- 링크를 여러 개 한 번에 붙여넣기, 재생목록 전체 받기
- 영상 화질 선택(최고, 4K, 1080p, 720p, 480p, 360p). 아이폰에서 바로 재생되는 H.264·AAC·MP4를 우선으로 받습니다.
- 음원만 받기(MP3 또는 M4A). 제목과 표지를 파일 안에 넣습니다.
- 진행률·속도·남은 시간 표시, 받은 파일을 바로 재생, 기기에 저장, 삭제
- `?url=링크&kind=audio`로 열면 바로 저장을 시작합니다(아이폰 단축어용).
- `APP_KEY` 비밀번호로 접속 제한

## 실행 (PC·Mac)

```bash
pip install -U yt-dlp          # ffmpeg도 설치하면 MP3 변환과 고화질 합치기가 됩니다
python3 app.py                 # http://localhost:8080
```

같은 Wi-Fi에 있는 아이폰·아이패드에서 쓰려면 이렇게 실행합니다.

```bash
HOST=0.0.0.0 APP_KEY=원하는비밀번호 python3 app.py
```

그다음 아이폰 사파리에서 `http://PC의IP주소:8080`을 열고, 공유 → '홈 화면에 추가'를 누르면 앱처럼 쓸 수 있습니다.

## 아이폰만 있을 때

무료 앱 **a-Shell**에서 yt-dlp를 직접 실행합니다.

```bash
pip install yt-dlp
cd ~/Documents
yt-dlp -f "b[ext=mp4]/b" "링크"            # 영상
yt-dlp -f "ba[ext=m4a]/ba" "링크"          # 음원(M4A)
```

받은 파일은 파일 앱 → a-Shell 폴더에 생깁니다.
단축어 앱에서 'Execute Command'(a-Shell) 동작을 공유 시트에 연결하면, 유튜브 앱에서 공유 → 단축어 실행만으로 저장됩니다.

## 잘 안 될 때

- **"Sign in to confirm you're not a bot"** 또는 로그인 요구: 브라우저 쿠키를 `cookies.txt`(Netscape 형식)로 내보내 `app.py`와 같은 폴더에 두세요.
- **사이트 구조가 바뀌어 실패**: `pip install -U yt-dlp`로 엔진을 최신으로 올리세요.
- **DRM 콘텐츠**(넷플릭스, 멜론·스포티파이 음원 등): 저장할 수 없습니다.

저작권이 있는 콘텐츠는 개인 감상 범위에서만 쓰세요. 다시 배포하면 안 됩니다.
