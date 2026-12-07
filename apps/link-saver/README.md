# 링크 저장소

링크를 붙여넣으면 **영상(MP4)** 또는 **음원(MP3/M4A)** 파일로 저장하는 개인용 웹앱입니다.
다운로드 엔진은 [yt-dlp](https://github.com/yt-dlp/yt-dlp)이고, 유튜브·인스타그램·틱톡·X·사운드클라우드·비메오·archive.org 등 [yt-dlp가 지원하는 사이트](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)에서 쓸 수 있습니다.

## 1안: 설치 없이 웹 주소로 쓰기

`https://leesechn.github.io/shuohao-skills/link/` 를 열고 링크를 붙여넣은 뒤 저장 → GitHub 창에서 Create를 누르면 됩니다.
GitHub 서버가 대신 받고, 1~3분 뒤 같은 화면에 ‘파일 받기’ 버튼이 생깁니다(24시간 보관).

- archive.org 등은 바로 됩니다(자동 점검 통과).
- **유튜브는 GitHub 서버 IP를 봇으로 막습니다.** 저장소 Settings → Secrets → Actions에 `YT_COOKIES`(cookies.txt 내용)를 넣으면 풀립니다. 외부 우회 서버나 자체 PO 토큰 생성기로도 시험했지만 IP 단위 차단이라 풀리지 않았습니다. 유튜브는 2안·3안을 쓰세요(내 폰 인터넷으로 받음).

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

## 2안: a-Shell (유튜브 포함, 내 폰 인터넷으로 받기)

a-Shell을 열고 아래 한 줄을 붙여넣고 실행합니다. 처음 한 번만 하면 됩니다.

```bash
mkdir -p ~/Documents/bin && curl -L https://raw.githubusercontent.com/leesechn/shuohao-skills/main/apps/link-saver/ashell/save.py -o ~/Documents/bin/save.py && python3 ~/Documents/bin/save.py update
```

쓰는 법:

```bash
python3 ~/Documents/bin/save.py                         # 클립보드 링크 → 영상
python3 ~/Documents/bin/save.py "링크" audio             # 음원(MP3)
python3 ~/Documents/bin/save.py "링크" video 720         # 화질 지정
python3 ~/Documents/bin/save.py "링크" video best list   # 재생목록 전체
```

받은 파일은 파일 앱 → a-Shell → 링크저장 폴더에 생깁니다. yt-dlp는 7일마다 알아서 업데이트됩니다.

## 3안: 단축어 (유튜브 앱에서 공유 → 바로 저장)

2안 설치를 먼저 해 두고, 단축어 앱에서 새 단축어를 만듭니다.

1. 이름은 `링크 저장`으로 하고, 설정(ⓘ)에서 **공유 시트에 보기**를 켭니다. 입력 유형은 URL·Safari 웹 페이지·텍스트로 정하고, 입력이 없으면 **클립보드**를 쓰도록 합니다.
2. **메뉴에서 선택** 동작을 넣고 항목을 `영상`, `음원` 두 개로 만듭니다.
3. `영상` 아래에 a-Shell의 **Execute Command** 동작을 넣고, 명령에 `python3 ~/Documents/bin/save.py "단축어 입력" video`를 씁니다. "단축어 입력"은 변수로 넣습니다. a-Shell 앱을 열어서 실행하는 옵션이 있으면 켭니다(긴 다운로드가 중간에 끊기지 않게).
4. `음원` 아래에도 같은 동작을 넣고, 끝의 `video`만 `audio`로 바꿉니다.

이제 유튜브·인스타 앱에서 공유 → `링크 저장` → 영상/음원을 고르면 됩니다.

## 잘 안 될 때

- **"Sign in to confirm you're not a bot"** 또는 로그인 요구: 브라우저 쿠키를 `cookies.txt`(Netscape 형식)로 내보내 `app.py`와 같은 폴더에 두세요.
- **사이트 구조가 바뀌어 실패**: `pip install -U yt-dlp`로 엔진을 최신으로 올리세요.
- **DRM 콘텐츠**(넷플릭스, 멜론·스포티파이 음원 등): 저장할 수 없습니다.

저작권이 있는 콘텐츠는 개인 감상 범위에서만 쓰세요. 다시 배포하면 안 됩니다.
