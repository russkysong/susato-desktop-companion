<div align="center">

<img src="docs/previews/portrait.png" width="340" alt="Ink portrait of Susato">

# Susato Desktop Companion

Susato Mikotoba (御琴羽 寿沙都), living quietly on your desktop.

**English** · [한국어](README.ko.md)

[Install](#install) · [Using her](#using-her) · [Codex](#susato-in-codex) · [Uninstall](#uninstall)

<img src="docs/previews/motions/standing.webp" width="220" alt="Susato standing quietly, breathing and blinking">

</div>

Susato stands in a corner of your screen, on top of your other windows. She breathes, takes short walks, and now and then stops for tea or a few pages of her book. She makes no sound and sends no notifications.

<p align="center">
<img src="docs/previews/motions/walk.webp" width="104" alt="Walk">
<img src="docs/previews/motions/sit.webp" width="104" alt="Sit down">
<img src="docs/previews/motions/tea.webp" width="104" alt="Drink tea">
<img src="docs/previews/motions/read.webp" width="104" alt="Read">
<img src="docs/previews/motions/think.webp" width="104" alt="Think">
<img src="docs/previews/motions/yawn.webp" width="104" alt="Sleepy">
<img src="docs/previews/motions/big-yawn.webp" width="104" alt="Yawn">
<img src="docs/previews/motions/smile.webp" width="104" alt="Smile">
<img src="docs/previews/motions/giggle.webp" width="104" alt="Giggle">
<img src="docs/previews/motions/delighted.webp" width="104" alt="Delighted">
<img src="docs/previews/motions/determined.webp" width="104" alt="Determined">
<img src="docs/previews/motions/surprised.webp" width="104" alt="Surprised">
<img src="docs/previews/motions/worry.webp" width="104" alt="Worried">
</p>

## Features

- **A life of her own.** Every 12 to 25 seconds she does something at random, with a short walk in between.
- **Easy to put away.** Hide her for an hour, or until you want her back.
- **A gentle focus timer.** She reads and thinks while you work for 25 or 50 minutes, then waits for your click to start the tea. No sound and no pop-ups.
- **More than one screen.** She stays where you put her, even after a restart.

## Install

Run her from the code. You can read everything first, and no warning appears. Choose your computer:

<details open>
<summary><b>Mac</b></summary>

You need macOS 14 or newer.

1. Open **Terminal**: press Command and Space, type `Terminal`, and press Return.
2. Paste this line and press Return.

   ```bash
   curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
   ```

If your Mac needs Python or Apple's free command line tools first, the script opens the right page or window and waits while you install them. Then Susato appears near the bottom of your screen. You can [read the script](install.sh) before you run it.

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

There is also an installer that needs no Python. It isn't registered with Apple or Microsoft, so your computer may warn you the first time.

- **Mac:** open [Susato for Mac](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Mac.dmg) and drag **Susato Desktop Companion** onto **Applications**. If macOS blocks her, choose **Done**, open **System Settings > Privacy & Security**, and choose **Open Anyway**.
- **Windows:** open [Susato for Windows](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Windows-Setup.exe) and follow the steps. If a blue warning appears, choose **More info**, then **Run anyway**.

</details>

Keep her folder, because she runs from it. She was made and tested on a Mac. She has not been tried on a real Windows or Linux computer yet.

## Using her

- **Click** her and she smiles.
- **Drag** her anywhere.
- **Right-click** her to open the menu. Her icon in the menu bar opens it too.

<p align="center"><img src="docs/previews/companion-menu.png" width="240" alt="Susato's menu"></p>

- **Hide for an hour:** she comes back by herself.
- **Motions:** pick one and see it now.
- **Tea break:** start a focus round, or have her stop for tea every hour or 2 hours. It is off at first.
- **Compact size:** half as big.
- **Start at login:** she starts with your computer.

After **Quit**, open Terminal in her folder and run `python3 install.py` to bring her back (on Windows, `py install.py`). If you used the installer, open her from Applications or the Start menu.

## Susato in Codex

She can also be your pet in Codex on your computer. You don't need the desktop app for this.

<p align="center">
<img src="docs/previews/codex/working.webp" width="96" alt="Working: Susato in Codex">
<img src="docs/previews/codex/reviewing.webp" width="96" alt="Reviewing: Susato in Codex">
<img src="docs/previews/codex/waiting.webp" width="96" alt="Waiting for you: Susato in Codex">
<img src="docs/previews/codex/done.webp" width="96" alt="Done: Susato in Codex">
<img src="docs/previews/codex/stuck.webp" width="96" alt="Stuck: Susato in Codex">
</p>

Codex pets get only a few pictures per motion, so she moves more simply here than on your desktop.

1. Open [her Codex folder](assets/codex/susato) and download `pet.json` and `spritesheet.png`.
2. In your home folder, open `.codex`, then `pets`. If there is no `pets` folder, make one. If you can't see `.codex` on a Mac, press Command, Shift and the period key.
3. Make a folder named `susato` in there and put both files in it.
4. In Codex, type `/pets` and choose Susato. If she isn't in the list, restart Codex.

## Uninstall

<details open>
<summary><b>If you ran her from the code</b></summary>

1. Turn off **Start at login** in her menu, then choose **Quit**.
2. Delete the `susato-desktop-companion` folder. On a Mac or Linux it is in your home folder. On Windows it is where you extracted the ZIP.
3. To erase her saved settings too, delete the `.coding-pet` folder in your home folder. If you can't see it on a Mac, press Command, Shift and the period key.

</details>

<details>
<summary><b>If you used the installer</b></summary>

- **Mac:** open the **Susato-Mac** file again, open **Uninstall Susato**, and choose **Remove**.
- **Windows:** open **Settings > Apps > Installed apps**, find **Susato Desktop Companion**, choose the three dots, then **Uninstall**.

Both also remove her saved settings and **Start at login**.

</details>

<details>
<summary><b>The Codex pet</b></summary>

1. In Codex, type `/pets` and choose another pet, or type `/pets off`.
2. Open the `.codex` folder in your home folder, then `pets`, and delete the `susato` folder.

</details>

## Coming next

Trucy Wright (成歩堂 みぬき) is the next companion.

## More

- [Development guide](docs/DEVELOPMENT.md): running from source, settings, artwork and tests

## Credits and licence

Susato Mikotoba (御琴羽 寿沙都) is a character from *The Great Ace Attorney Chronicles*, part of CAPCOM's *Ace Attorney* series.

The code is under the [MIT licence](LICENSE). It covers the code, not Susato or her pictures.
