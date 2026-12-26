<div align="center">

<img src="docs/previews/portrait.png" width="340" alt="Ink portrait of Susato">

# Susato Desktop Companion

Susato Mikotoba (御琴羽 寿沙都) from *The Great Ace Attorney*, on your desktop.

**English** · [한국어](README.ko.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

[Install](#install) · [How to use](#how-to-use) · [Codex](#susato-in-codex)

<img src="docs/previews/desktop.webp" width="840" alt="Susato on a Mac desktop: she reads her book, sits down, and gets up again">

</div>

Susato stands on your screen while you get on with your day. She isn't a coding tool, just someone to keep you company. Every now and then she takes a short walk, stops for tea, or opens her book. That's it.

<p align="center">
<img src="docs/previews/motions/walk.webp" width="150" alt="Walk">
<img src="docs/previews/motions/sit.webp" width="150" alt="Sit down">
<img src="docs/previews/motions/tea.webp" width="150" alt="Drink tea">
<img src="docs/previews/motions/read.webp" width="150" alt="Read">
<img src="docs/previews/motions/think.webp" width="150" alt="Think">
<img src="docs/previews/motions/yawn.webp" width="150" alt="Sleepy">
<img src="docs/previews/motions/big-yawn.webp" width="150" alt="Yawn">
<img src="docs/previews/motions/smile.webp" width="150" alt="Smile">
<img src="docs/previews/motions/giggle.webp" width="150" alt="Giggle">
<img src="docs/previews/motions/delighted.webp" width="150" alt="Delighted">
<img src="docs/previews/motions/determined.webp" width="150" alt="Determined">
<img src="docs/previews/motions/surprised.webp" width="150" alt="Surprised">
<img src="docs/previews/motions/worry.webp" width="150" alt="Worried">
</p>

## Install

Choose your computer.

<details open>
<summary><b>Mac</b></summary>

You need macOS 14 or newer.

1. Open **Terminal**: press Command and Space, type `Terminal`, and press Return.
2. Paste this line and press Return.

   ```bash
   curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
   ```

If Python or Apple's command line tools are missing, the script opens their installer and waits for you. When it finishes, Susato appears near the bottom of your screen. You can [read the script](install.sh) first.

</details>

<details>
<summary><b>Windows</b></summary>

1. Install [Python](https://www.python.org/downloads/) 3.12 or newer.
2. On this page, choose **Code**, then **Download ZIP**. Right-click the downloaded file and choose **Extract All**.
3. Open the extracted folder until you see `install.py`. Right-click an empty space and choose **Open in Terminal**.
4. Type this and press Enter:

   ```bash
   py install.py
   ```

</details>

<details>
<summary><b>Linux</b></summary>

You need Python 3.12 or newer and Git.

```bash
curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
```

</details>

<details>
<summary><b>Installer, without Python (not recommended)</b></summary>

The installer isn't registered with Apple or Microsoft, so your computer may warn you the first time.

- **Mac:** open [Susato for Mac](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Mac.dmg) and drag **Susato Desktop Companion** onto **Applications**. If macOS blocks her, choose **Done**, open **System Settings > Privacy & Security**, and choose **Open Anyway**.
- **Windows:** open [Susato for Windows](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Windows-Setup.exe) and follow the steps. If a blue warning appears, choose **More info**, then **Run anyway**.

</details>

If you installed from Terminal or the ZIP, don't delete the `susato-desktop-companion` folder. She runs from it.

## How to use

Right-click her for the menu. Her icon in the menu bar or taskbar opens it too.

<p align="center"><img src="docs/previews/menu.webp" width="640" alt="Right-click Susato, open Motions and choose Drink tea, and she drinks her tea"></p>

- **Hide 1 hour:** she comes back by herself.
- **Motions:** pick one to see it now.
- **Tea break:** set 25 or 50 minutes, and she reads and thinks while you work. When the time is up, click her and she has her tea while you take a break. You can also just have her drink tea every hour or 2 hours.
- **Half size:** makes her smaller, if you want more room.
- **Start at login:** she starts with your computer.

To bring her back after **Quit**:

- **Mac or Linux:** open Terminal and run `python3 ~/susato-desktop-companion/install.py`.
- **Windows:** open Terminal in her folder and run `py install.py`.
- **If you used the installer:** open her from Applications or the Start menu.

## Susato in Codex

If you use Codex on your computer, you can have her there too, through its "pets" feature. You don't need to install this app.

<p align="center">
<img src="docs/previews/codex/working.webp" width="132" alt="Working: Susato in Codex">
<img src="docs/previews/codex/reviewing.webp" width="132" alt="Reviewing: Susato in Codex">
<img src="docs/previews/codex/waiting.webp" width="132" alt="Waiting for you: Susato in Codex">
<img src="docs/previews/codex/done.webp" width="132" alt="Done: Susato in Codex">
<img src="docs/previews/codex/stuck.webp" width="132" alt="Stuck: Susato in Codex">
</p>

Codex allows only a few pictures per motion, so she moves less smoothly there.

### Download her for Codex

On a Mac or Linux, open Terminal, paste this line and press Return. It downloads her straight into Codex's `pets` folder.

```bash
curl -fsSL --create-dirs --output-dir ~/.codex/pets/susato -O "https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/assets/codex/susato/{pet.json,spritesheet.png}"
```

Then choose her.

- **Desktop app:** open **Settings > pets**, choose Susato, and type `/pet` in the chat box. If she isn't in the list, choose **Refresh**.
- **Terminal:** type `/pets` in Codex and choose Susato.

<details>
<summary><b>Windows, or without Terminal</b></summary>

1. Open [pet.json](assets/codex/susato/pet.json) and choose the download button at the top right of the file. Do the same with [spritesheet.png](assets/codex/susato/spritesheet.png).
2. In your home folder (on Windows, `C:\Users\your name`), open `.codex`, then `pets`. If there is no `pets` folder, make one. If you can't see `.codex` on a Mac, press `Command+Shift+.`
3. Make a folder named `susato` in there and put both files in it.
4. Choose her the same way as above.

</details>

## Uninstall

<details open>
<summary><b>If you ran her from the code</b></summary>

1. Turn off **Start at login** in her menu, then choose **Quit**.
2. Delete the `susato-desktop-companion` folder. On a Mac or Linux it is in your home folder. On Windows it is where you extracted the ZIP.
3. To erase her saved settings too, delete the `.coding-pet` folder in your home folder (on Windows, `C:\Users\your name`). If you can't see it on a Mac, press `Command+Shift+.`

</details>

<details>
<summary><b>If you used the installer</b></summary>

- **Mac:** open the **Susato-Mac** file again, open **Uninstall Susato**, and choose **Remove**.
- **Windows:** open **Settings > Apps > Installed apps**, find **Susato Desktop Companion**, choose the three dots, then **Uninstall**.

Both also remove her saved settings and **Start at login**.

</details>

<details>
<summary><b>If you used her in Codex</b></summary>

1. In the desktop app, open **Settings > pets** and choose another one. In the terminal, type `/pets off`.
2. Open the `.codex` folder in your home folder, then `pets`, and delete the `susato` folder.

</details>

## Coming next

Trucy Wright (成歩堂 みぬき) is the next companion.

<p align="center">
<img src="docs/previews/trucy.webp" width="520" alt="Trucy Wright's hat trick: Mr. Hat pops out of a bundle and she puts her hat on him">
</p>

## Thank you

Thanks for having her. If she makes your day a little nicer, a star ⭐ helps other *Ace Attorney* fans find her.

## Credits and licence

Susato Mikotoba (御琴羽 寿沙都) is a character from *The Great Ace Attorney Chronicles*, part of CAPCOM's *Ace Attorney* series.

The code is under the [MIT licence](LICENSE). It doesn't cover Susato or her pictures.

To change the code or build the app yourself, see the [development guide](docs/DEVELOPMENT.md).
