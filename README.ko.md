<div align="center">

<img src="docs/previews/portrait.png" width="340" alt="먹으로 그린 스사토의 옆모습">

# Susato Desktop Companion

바탕화면에서 만나는 미코토바 스사토(御琴羽 寿沙都)

[English](README.md) · **한국어** · [Русский](README.ru.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

[설치](#설치) · [사용](#사용) · [Codex](#codex에서-쓰기)

<img src="docs/previews/desktop.webp" width="840" alt="Mac 바탕화면에서 책을 읽다가 앉았다 일어나는 스사토">

</div>

〈대역전재판〉 시리즈 등장인물인 스사토가 바탕화면에서 지내는 앱입니다. 코딩을 도와주는 앱은 아니고, 그냥 곁에 있어 줍니다. 평소에는 가만히 서 있다가 이따금 걸어 다니거나, 차를 마시거나, 책을 읽습니다. 그게 전부입니다.

<p align="center">
<img src="docs/previews/motions/walk.webp" width="150" alt="걷는 스사토">
<img src="docs/previews/motions/sit.webp" width="150" alt="앉아 있는 스사토">
<img src="docs/previews/motions/tea.webp" width="150" alt="차를 마시는 스사토">
<img src="docs/previews/motions/read.webp" width="150" alt="책을 읽는 스사토">
<img src="docs/previews/motions/think.webp" width="150" alt="생각에 잠긴 스사토">
<img src="docs/previews/motions/yawn.webp" width="150" alt="졸려서 작게 하품하는 스사토">
<img src="docs/previews/motions/big-yawn.webp" width="150" alt="크게 하품하는 스사토">
<img src="docs/previews/motions/smile.webp" width="150" alt="미소 짓는 스사토">
<img src="docs/previews/motions/giggle.webp" width="150" alt="손으로 입을 가리고 웃는 스사토">
<img src="docs/previews/motions/delighted.webp" width="150" alt="기뻐하는 스사토">
<img src="docs/previews/motions/determined.webp" width="150" alt="두 주먹을 쥔 스사토">
<img src="docs/previews/motions/surprised.webp" width="150" alt="놀란 스사토">
<img src="docs/previews/motions/worry.webp" width="150" alt="걱정하는 스사토">
</p>

## 설치

사용하는 OS를 고르세요.

<details open>
<summary><b>Mac</b></summary>

macOS 14 이상에서 쓸 수 있습니다.

1. Command+스페이스바를 누르고 `터미널`을 검색해서 엽니다.
2. 아래 명령어를 붙여넣고 Return 키를 누릅니다.

   ```bash
   curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
   ```

Python이나 Apple 개발 도구가 없으면 설치 화면이 먼저 열립니다. 설치를 마칠 때까지 기다렸다가 알아서 이어서 진행하고, 끝나면 스사토가 화면 아래쪽에 나타납니다. 어떤 일을 하는 명령어인지는 [install.sh](install.sh)에서 미리 볼 수 있습니다.

</details>

<details>
<summary><b>Windows</b></summary>

1. [Python](https://www.python.org/downloads/) 3.12 이상을 설치합니다.
2. 이 페이지 위쪽의 **Code** 버튼을 누르고 **Download ZIP**을 선택합니다.
3. 내려받은 파일의 압축을 풀고, `install.py`가 있는 폴더를 엽니다.
4. 폴더의 빈 곳을 마우스 오른쪽 버튼으로 누르고 **터미널에서 열기**를 선택합니다.
5. 아래 명령어를 입력하고 Enter 키를 누릅니다.

   ```bash
   py install.py
   ```

</details>

<details>
<summary><b>Linux</b></summary>

Python 3.12 이상과 Git을 먼저 설치한 다음, 터미널에서 아래 명령어를 실행합니다.

```bash
curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
```

</details>

<details>
<summary><b>Python 없이 설치하기 (권장하지 않음)</b></summary>

설치 파일이 Apple이나 Microsoft에 등록되어 있지 않아서, 처음 열 때 보안 경고가 나올 수 있습니다.

- **Mac**: [Susato-Mac.dmg](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Mac.dmg)를 열고 **Susato Desktop Companion**을 **Applications** 폴더로 옮깁니다. 앱이 열리지 않으면 경고 창에서 **완료**를 누르고, **시스템 설정 > 개인정보 보호 및 보안**에서 **그래도 열기**를 누릅니다.
- **Windows**: [Susato-Windows-Setup.exe](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Windows-Setup.exe)를 열고 화면에 나오는 순서대로 설치합니다. 파란색 경고 창이 나오면 **추가 정보**를 누른 다음 **실행**을 누릅니다.

</details>

터미널이나 ZIP으로 설치했다면 `susato-desktop-companion` 폴더를 지우지 마세요. 스사토가 이 폴더에 있는 파일로 실행됩니다.

## 사용

스사토를 마우스 오른쪽 버튼으로 누르면 메뉴가 열립니다. 메뉴 막대나 작업 표시줄에 있는 스사토 아이콘을 눌러도 됩니다.

<p align="center"><img src="docs/previews/menu.webp" width="640" alt="스사토를 마우스 오른쪽 버튼으로 눌러 Motions에서 Drink tea를 고르면 스사토가 차를 마십니다"></p>

- **Hide 1 hour**: 한 시간 동안 숨깁니다. 한 시간이 지나면 알아서 다시 나옵니다.
- **Motions**: 고른 동작을 바로 보여 줍니다.
- **Tea break**: 25분이나 50분을 고르면 일하는 동안 스사토도 책을 읽거나 생각에 잠깁니다. 시간이 되었을 때 클릭하면 차를 마시니 함께 쉬면 됩니다. 1시간이나 2시간마다 차만 마시게 할 수도 있습니다.
- **Half size**: 화면을 넓게 쓰고 싶을 때 스사토를 절반 크기로 줄입니다.
- **Start at login**: 컴퓨터를 켜고 로그인하면 스사토도 함께 나옵니다.

**Quit**으로 끝낸 뒤 다시 켜는 방법:

- **Mac, Linux:** 터미널을 열고 `python3 ~/susato-desktop-companion/install.py`를 실행합니다.
- **Windows:** 스사토 폴더에서 터미널을 열고 `py install.py`를 실행합니다.
- **설치 파일로 설치한 경우:** 응용 프로그램 폴더나 시작 메뉴에서 엽니다.

## Codex에서 쓰기

Codex를 쓰고 있다면 이 앱을 설치하지 않고도 Codex의 ‘pets’ 기능으로 스사토를 띄울 수 있습니다.

<p align="center">
<img src="docs/previews/codex/working-ko.webp" width="132" alt="Codex가 작업할 때 스사토의 모습">
<img src="docs/previews/codex/reviewing-ko.webp" width="132" alt="Codex가 검토할 때 스사토의 모습">
<img src="docs/previews/codex/waiting-ko.webp" width="132" alt="Codex가 대답을 기다릴 때 스사토의 모습">
<img src="docs/previews/codex/done-ko.webp" width="132" alt="Codex가 일을 마쳤을 때 스사토의 모습">
<img src="docs/previews/codex/stuck-ko.webp" width="132" alt="Codex가 문제가 생겼을 때 스사토의 모습">
</p>

Codex의 ‘pets’에는 동작마다 그림을 몇 장만 넣을 수 있어서, 이 앱만큼 부드럽게 움직이지는 않습니다.

### Codex용으로 내려받기

Mac이나 Linux에서는 터미널을 열고 아래 명령어를 붙여넣은 다음 Return 키를 누릅니다. 필요한 파일이 Codex의 `pets` 폴더에 바로 저장됩니다.

```bash
curl -fsSL --create-dirs --output-dir ~/.codex/pets/susato -O "https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/assets/codex/susato/{pet.json,spritesheet.png}"
```

그다음 스사토를 고릅니다.

- **Codex 앱**: **설정 > pets**에서 Susato를 고르고, 채팅창에 `/pet`을 입력합니다. 목록에 없으면 **새로 고침**을 누릅니다.
- **터미널**: Codex에 `/pets`를 입력하고 Susato를 고릅니다.

<details>
<summary><b>Windows를 쓰거나 터미널을 쓰지 않을 때</b></summary>

1. [pet.json](assets/codex/susato/pet.json)을 열고 파일 오른쪽 위에 있는 다운로드 버튼을 누릅니다. [spritesheet.png](assets/codex/susato/spritesheet.png)도 똑같이 내려받습니다.
2. 홈 폴더(Windows에서는 `C:\Users\사용자 이름`)에 있는 `.codex` 폴더를 열고, 그 안의 `pets` 폴더를 엽니다. `pets` 폴더가 없으면 직접 만듭니다. Mac에서 `.codex` 폴더가 보이지 않으면 `Command+Shift+.`를 누릅니다.
3. 그 안에 `susato`라는 폴더를 만들고, 내려받은 파일 두 개를 넣습니다.
4. 위와 같은 방법으로 Susato를 고릅니다.

</details>

## 삭제

<details open>
<summary><b>코드로 설치했을 때</b></summary>

1. 스사토의 메뉴에서 **Start at login**을 끄고 **Quit**을 누릅니다.
2. `susato-desktop-companion` 폴더를 지웁니다. 위의 순서대로 설치했다면 Mac과 Linux에서는 홈 폴더에 있고, Windows에서는 압축을 푼 곳에 있습니다.
3. 저장된 설정까지 지우려면 홈 폴더(Windows에서는 `C:\Users\사용자 이름`)의 `.coding-pet` 폴더도 지웁니다. Mac에서 폴더가 보이지 않으면 `Command+Shift+.`를 누릅니다.

</details>

<details>
<summary><b>설치 파일로 설치했을 때</b></summary>

저장된 설정도 함께 지워집니다.

- **Mac**: `Susato-Mac.dmg`를 다시 열고 **Uninstall Susato**를 실행한 다음 **Remove**를 누릅니다.
- **Windows**: **설정 > 앱 > 설치된 앱**에서 **Susato Desktop Companion**을 찾아 제거합니다.

</details>

<details>
<summary><b>Codex에서 쓰고 있을 때</b></summary>

1. Codex 앱에서는 **설정 > pets**에서 다른 캐릭터를 고릅니다. 터미널에서는 `/pets off`를 입력합니다.
2. 홈 폴더의 `.codex/pets` 폴더에 있는 `susato` 폴더를 지웁니다.

</details>

## 다음 캐릭터

다음에는 나루호도 미누키(成歩堂 みぬき)가 나올 예정입니다.

<p align="center">
<img src="docs/previews/trucy.webp" width="520" alt="미누키가 보따리에서 나온 미스터 햇에게 모자를 씌워 주는 마술">
</p>

## 감사합니다

스사토를 맞아 주셔서 감사합니다. 스사토 덕분에 하루가 조금 더 즐거워졌다면 ⭐ 별을 눌러 주세요. 다른 〈역전재판〉 팬들이 스사토를 찾는 데 도움이 됩니다.

## Credits and licence

Susato Mikotoba (御琴羽 寿沙都) is a character from *The Great Ace Attorney Chronicles*, part of CAPCOM's *Ace Attorney* series.

The code is under the [MIT licence](LICENSE). It doesn't cover Susato or her pictures.

To change the code or build the app yourself, see the [development guide](docs/DEVELOPMENT.md).
