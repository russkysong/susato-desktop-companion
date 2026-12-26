<div align="center">

<img src="docs/previews/portrait.png" width="340" alt="水墨风格的寿沙都侧脸">

# Susato Desktop Companion

让《大逆转裁判》的御琴羽寿沙都来到你的桌面。

[English](README.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · **简体中文**

[安装](#安装) · [使用方法](#使用方法) · [Codex](#在-codex-里使用)

<img src="docs/previews/desktop.webp" width="840" alt="寿沙都在 Mac 桌面上看书、坐下，然后又站起来">

</div>

你忙你的，寿沙都就站在屏幕上陪着你。她不会帮你写代码，只是偶尔走一走、喝杯茶，或者翻开书看一会儿。就这么简单。

<p align="center">
<img src="docs/previews/motions/walk.webp" width="150" alt="走路的寿沙都">
<img src="docs/previews/motions/sit.webp" width="150" alt="坐下的寿沙都">
<img src="docs/previews/motions/tea.webp" width="150" alt="喝茶的寿沙都">
<img src="docs/previews/motions/read.webp" width="150" alt="看书的寿沙都">
<img src="docs/previews/motions/think.webp" width="150" alt="想事情的寿沙都">
<img src="docs/previews/motions/yawn.webp" width="150" alt="犯困的寿沙都">
<img src="docs/previews/motions/big-yawn.webp" width="150" alt="打哈欠的寿沙都">
<img src="docs/previews/motions/smile.webp" width="150" alt="微笑的寿沙都">
<img src="docs/previews/motions/giggle.webp" width="150" alt="掩嘴轻笑的寿沙都">
<img src="docs/previews/motions/delighted.webp" width="150" alt="开心的寿沙都">
<img src="docs/previews/motions/determined.webp" width="150" alt="握紧双拳、干劲十足的寿沙都">
<img src="docs/previews/motions/surprised.webp" width="150" alt="吃惊的寿沙都">
<img src="docs/previews/motions/worry.webp" width="150" alt="担心的寿沙都">
</p>

## 安装

请选择你的系统。

<details open>
<summary><b>Mac</b></summary>

需要 macOS 14 或更新版本。

1. 按 Command+空格键，输入 `终端`，再按 Return 键。
2. 粘贴下面这行命令，按 Return 键。

   ```bash
   curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
   ```

如果电脑上没有 Python 或 Apple 的开发者工具，会先弹出安装窗口或打开下载页面。装好后会自动继续，寿沙都就会出现在屏幕下方。想先看看这行命令会做什么，可以打开 [install.sh](install.sh)。

</details>

<details>
<summary><b>Windows</b></summary>

1. 安装 [Python](https://www.python.org/downloads/) 3.12 或更新版本。
2. 点击本页上方的 **Code** 按钮，选择 **Download ZIP**。
3. 右键点击下载的 ZIP 文件，选择 **全部解压缩**，然后打开 `install.py` 所在的文件夹。
4. 右键点击文件夹里的空白处，选择 **在终端中打开**。
5. 输入下面这行命令，按 Enter 键。

   ```bash
   py install.py
   ```

</details>

<details>
<summary><b>Linux</b></summary>

先装好 Git 和 Python 3.12 或更新版本，然后在终端里运行：

```bash
curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
```

</details>

<details>
<summary><b>不装 Python，直接用安装包（不推荐）</b></summary>

安装包没有经过 Apple 和 Microsoft 认证，第一次打开时可能会出现警告。

- **Mac：** 打开 [Susato-Mac.dmg](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Mac.dmg)，把 **Susato Desktop Companion** 拖到 **Applications**（应用程序）文件夹。如果打不开，先在警告窗口点 **完成**，再到 **系统设置 > 隐私与安全性**，往下滚动，点 **仍要打开**。
- **Windows：** 打开 [Susato-Windows-Setup.exe](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Windows-Setup.exe)，按提示安装。如果出现蓝色警告窗口，先点 **更多信息**，再点 **仍要运行**。

</details>

如果是用终端或 ZIP 安装的，请不要删除 `susato-desktop-companion` 文件夹，寿沙都要靠里面的文件运行。

## 使用方法

右键点击寿沙都就能打开菜单。点击菜单栏或任务栏里的寿沙都图标也可以。

<p align="center"><img src="docs/previews/menu.webp" width="640" alt="右键点击寿沙都，在 Motions 里选择 Drink tea，她就会喝茶"></p>

- **Hide 1 hour：** 离开一小时，到时间会自己回来。
- **Motions：** 选一个动作，她马上做给你看。
- **Tea break：** 选 25 或 50 分钟，你工作的时候，她会看书或想事情。时间到了点她一下，她去喝茶，你也休息一会儿。也可以只让她每 1 小时或 2 小时喝一次茶。
- **Half size：** 缩小到一半，给屏幕多留点空间。
- **Start at login：** 登录电脑后，她会自动出现。

选择 **Quit** 退出后，想让她回来：

- **Mac 和 Linux：** 打开终端，运行 `python3 ~/susato-desktop-companion/install.py`。
- **Windows：** 在寿沙都的文件夹里打开终端，运行 `py install.py`。
- **用安装包安装的：** 从“应用程序”文件夹或“开始”菜单打开。

## 在 Codex 里使用

如果你在用 Codex，也可以通过它的“pets”功能把寿沙都放进去，不需要安装这个应用。

<p align="center">
<img src="docs/previews/codex/working-zh.webp" width="132" alt="Codex 工作时的寿沙都">
<img src="docs/previews/codex/reviewing-zh.webp" width="132" alt="Codex 检查时的寿沙都">
<img src="docs/previews/codex/waiting-zh.webp" width="132" alt="Codex 等你回复时的寿沙都">
<img src="docs/previews/codex/done-zh.webp" width="132" alt="Codex 完成时的寿沙都">
<img src="docs/previews/codex/stuck-zh.webp" width="132" alt="Codex 遇到问题时的寿沙都">
</p>

Codex 里每个动作只能用几张图，所以她动起来没有这个应用里那么流畅。

### 下载到 Codex

在 Mac 或 Linux 上打开终端，粘贴下面这行命令，按 Return 键。文件会直接保存到 Codex 的 `pets` 文件夹。

```bash
curl -fsSL --create-dirs --output-dir ~/.codex/pets/susato -O "https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/assets/codex/susato/{pet.json,spritesheet.png}"
```

然后选择寿沙都。

- **Codex 应用：** 打开 **设置 > pets**，选择 Susato，再在聊天框里输入 `/pet`。如果列表里没有她，点一下 **刷新**。
- **终端：** 在 Codex 里输入 `/pets`，选择 Susato。

<details>
<summary><b>用 Windows，或者不想用终端</b></summary>

1. 打开 [pet.json](assets/codex/susato/pet.json)，点击文件右上方的下载按钮。[spritesheet.png](assets/codex/susato/spritesheet.png) 也用同样的方法下载。
2. 在个人文件夹（Windows 上是 `C:\Users\用户名`）里打开 `.codex`，再打开 `pets`。没有 `pets` 文件夹就新建一个。如果在 Mac 上看不到 `.codex`，按 `Command+Shift+.`。
3. 在里面新建一个名为 `susato` 的文件夹，把两个文件放进去。
4. 按上面的方法选择 Susato。

</details>

## 卸载

<details open>
<summary><b>用终端或 ZIP 安装的</b></summary>

1. 在寿沙都的菜单里关掉 **Start at login**，再点 **Quit**。
2. 删除 `susato-desktop-companion` 文件夹。Mac 和 Linux 上它在个人文件夹里，Windows 上在你解压 ZIP 的地方。
3. 如果想把保存的设置也删掉，再删除个人文件夹（Windows 上是 `C:\Users\用户名`）里的 `.coding-pet` 文件夹。如果在 Mac 上看不到，按 `Command+Shift+.`。

</details>

<details>
<summary><b>用安装包安装的</b></summary>

- **Mac：** 再次打开 `Susato-Mac.dmg`，运行 **Uninstall Susato**，然后点 **Remove**。
- **Windows：** 打开 **设置 > 应用 > 安装的应用**，找到 **Susato Desktop Companion**，点右边的三个点，选择 **卸载**。

保存的设置和 **Start at login** 也会一起删除。

</details>

<details>
<summary><b>在 Codex 里用的</b></summary>

1. 在 Codex 应用里打开 **设置 > pets**，换成别的角色。如果是在终端里用 Codex，就在 Codex 里输入 `/pets off`。
2. 在个人文件夹里打开 `.codex`，再打开 `pets`，删除 `susato` 文件夹。

</details>

## 下一位角色

下一位是成步堂美贯。

<p align="center">
<img src="docs/previews/trucy.webp" width="520" alt="成步堂美贯的魔术：帽子君从包裹里冒出来，她把自己的礼帽戴到他头上">
</p>

## 谢谢

谢谢你把寿沙都带回家。如果她让你开心了一点，欢迎点个 ⭐ Star，让更多《逆转裁判》的粉丝也能找到她。

## Credits and licence

Susato Mikotoba (御琴羽 寿沙都) is a character from *The Great Ace Attorney Chronicles*, part of CAPCOM's *Ace Attorney* series.

The code is under the [MIT licence](LICENSE). It doesn't cover Susato or her pictures.

To change the code or build the app yourself, see the [development guide](docs/DEVELOPMENT.md).
