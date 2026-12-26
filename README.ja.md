<div align="center">

<img src="docs/previews/portrait.png" width="340" alt="墨で描いた寿沙都の横顔">

# Susato Desktop Companion

デスクトップで会える、御琴羽 寿沙都。

[English](README.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · **日本語** · [简体中文](README.zh-CN.md)

[インストール](#インストール) · [使い方](#使い方) · [Codex](#codexで使う)

<img src="docs/previews/desktop.webp" width="840" alt="Macのデスクトップで本を読み、座って、また立ち上がる寿沙都">

</div>

『大逆転裁判』の御琴羽 寿沙都をデスクトップに迎えられるアプリです。コーディングを手伝うアプリではなく、ただそばにいてくれます。ふだんは静かに立っていて、ときどき歩いたり、お茶を飲んだり、本を読んだりします。それだけです。

<p align="center">
<img src="docs/previews/motions/walk.webp" width="150" alt="歩く寿沙都">
<img src="docs/previews/motions/sit.webp" width="150" alt="座る寿沙都">
<img src="docs/previews/motions/tea.webp" width="150" alt="お茶を飲む寿沙都">
<img src="docs/previews/motions/read.webp" width="150" alt="本を読む寿沙都">
<img src="docs/previews/motions/think.webp" width="150" alt="考えごとをする寿沙都">
<img src="docs/previews/motions/yawn.webp" width="150" alt="眠そうに小さくあくびをする寿沙都">
<img src="docs/previews/motions/big-yawn.webp" width="150" alt="大きくあくびをする寿沙都">
<img src="docs/previews/motions/smile.webp" width="150" alt="ほほえむ寿沙都">
<img src="docs/previews/motions/giggle.webp" width="150" alt="口元に手を当てて笑う寿沙都">
<img src="docs/previews/motions/delighted.webp" width="150" alt="喜ぶ寿沙都">
<img src="docs/previews/motions/determined.webp" width="150" alt="両手のこぶしを握って意気込む寿沙都">
<img src="docs/previews/motions/surprised.webp" width="150" alt="驚く寿沙都">
<img src="docs/previews/motions/worry.webp" width="150" alt="心配する寿沙都">
</p>

## インストール

お使いのOSを選んでください。

<details open>
<summary><b>Mac</b></summary>

macOS 14以降で使えます。

1. Command+スペースキーを押してSpotlightを開き、`ターミナル`と入力してReturnキーを押します。
2. 次のコマンドを貼り付けて、Returnキーを押します。

   ```bash
   curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
   ```

PythonやAppleの開発ツールがない場合は、先にそのインストール画面が開きます。インストールが終わると自動で続きが進み、寿沙都が画面の下のほうに現れます。コマンドの中身は[install.sh](install.sh)で確認できます。

</details>

<details>
<summary><b>Windows</b></summary>

1. [Python](https://www.python.org/downloads/) 3.12以降をインストールします。
2. このページの上にある **Code** ボタンを押し、**Download ZIP** を選びます。
3. ダウンロードしたZIPファイルを右クリックして **すべて展開** を選び、`install.py`が入っているフォルダーを開きます。
4. フォルダーの何もないところを右クリックし、**ターミナルで開く** を選びます。
5. 次のコマンドを入力して、Enterキーを押します。

   ```bash
   py install.py
   ```

</details>

<details>
<summary><b>Linux</b></summary>

先にPython 3.12以降とGitをインストールし、ターミナルで次のコマンドを実行します。

```bash
curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
```

</details>

<details>
<summary><b>Pythonなしでインストールする（非推奨）</b></summary>

インストーラーはAppleやMicrosoftに登録されていないため、初めて開くときに警告が出ることがあります。

- **Mac**: [Susato-Mac.dmg](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Mac.dmg)を開き、**Susato Desktop Companion** を **Applications** フォルダーにドラッグします。開けない場合は、警告画面で **完了** を押し、**システム設定 > プライバシーとセキュリティ** で **このまま開く** を押します。
- **Windows**: [Susato-Windows-Setup.exe](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Windows-Setup.exe)を開き、画面の案内に沿ってインストールします。青い警告画面が出たら、**詳細情報**、**実行** の順に押します。

</details>

ターミナルやZIPからインストールした場合は、`susato-desktop-companion`フォルダーを削除しないでください。寿沙都はこのフォルダーのファイルで動いています。

## 使い方

寿沙都を右クリックすると、メニューが開きます。メニューバーやタスクバーにある寿沙都のアイコンからも開けます。

<p align="center"><img src="docs/previews/menu.webp" width="640" alt="寿沙都を右クリックし、MotionsからDrink teaを選ぶと、寿沙都がお茶を飲みます"></p>

- **Hide 1 hour**: 1時間だけ隠れます。時間がたつと、また戻ってきます。
- **Motions**: 選んだ動きをすぐに見せてくれます。
- **Tea break**: 25分か50分を選ぶと、作業のあいだ、寿沙都も本を読んだり考えごとをしたりします。時間になったら、寿沙都をクリックしてください。お茶を飲むので、一緒に休憩しましょう。1時間か2時間ごとに、お茶だけ飲んでもらうこともできます。
- **Half size**: 画面を広く使いたいときに、寿沙都を半分の大きさにします。
- **Start at login**: パソコンにログインすると、寿沙都も一緒に出てきます。

**Quit** で終了したあと、もう一度呼ぶには:

- **MacとLinux**: ターミナルを開き、`python3 ~/susato-desktop-companion/install.py`を実行します。
- **Windows**: 寿沙都のフォルダーでターミナルを開き、`py install.py`を実行します。
- **インストーラーを使った場合**: アプリケーションフォルダーかスタートメニューから開きます。

## Codexで使う

Codexを使っているなら、このアプリをインストールしなくても、Codexの「pets」機能で寿沙都を表示できます。

<p align="center">
<img src="docs/previews/codex/working-ja.webp" width="132" alt="Codexが作業しているときの寿沙都">
<img src="docs/previews/codex/reviewing-ja.webp" width="132" alt="Codexが確認しているときの寿沙都">
<img src="docs/previews/codex/waiting-ja.webp" width="132" alt="Codexが返事を待っているときの寿沙都">
<img src="docs/previews/codex/done-ja.webp" width="132" alt="Codexが作業を終えたときの寿沙都">
<img src="docs/previews/codex/stuck-ja.webp" width="132" alt="Codexに問題が起きたときの寿沙都">
</p>

Codexの「pets」では、1つの動きに使える絵が数枚だけなので、このアプリほどなめらかには動きません。

### Codex用にダウンロードする

MacかLinuxでは、ターミナルを開いて次のコマンドを貼り付け、Returnキーを押します。必要なファイルが、Codexの`pets`フォルダーに直接保存されます。

```bash
curl -fsSL --create-dirs --output-dir ~/.codex/pets/susato -O "https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/assets/codex/susato/{pet.json,spritesheet.png}"
```

次に、寿沙都を選びます。

- **Codexアプリ**: **設定 > pets** でSusatoを選び、チャット欄に`/pet`と入力します。一覧にない場合は **更新** を押します。
- **ターミナル**: Codexで`/pets`と入力し、Susatoを選びます。

<details>
<summary><b>Windowsの場合や、ターミナルを使わない場合</b></summary>

1. [pet.json](assets/codex/susato/pet.json)を開き、ファイルの右上にあるダウンロードボタンを押します。[spritesheet.png](assets/codex/susato/spritesheet.png)も同じようにダウンロードします。
2. ホームフォルダー（Windowsでは`C:\Users\ユーザー名`）の`.codex`フォルダーを開き、その中の`pets`フォルダーを開きます。`pets`フォルダーがなければ作ります。Macで`.codex`フォルダーが見えないときは、`Command+Shift+.`を押します。
3. その中に`susato`というフォルダーを作り、ダウンロードした2つのファイルを入れます。
4. 上と同じ方法でSusatoを選びます。

</details>

## アンインストール

<details open>
<summary><b>ターミナルやZIPからインストールした場合</b></summary>

1. 寿沙都のメニューで **Start at login** をオフにし、**Quit** を押します。
2. `susato-desktop-companion`フォルダーを削除します。上の手順でインストールした場合、MacとLinuxではホームフォルダーに、Windowsでは展開した場所にあります。
3. 保存された設定も消すには、ホームフォルダー（Windowsでは`C:\Users\ユーザー名`）の`.coding-pet`フォルダーも削除します。Macでフォルダーが見えないときは、`Command+Shift+.`を押します。

</details>

<details>
<summary><b>インストーラーを使った場合</b></summary>

保存された設定も一緒に削除されます。

- **Mac**: `Susato-Mac.dmg`をもう一度開き、**Uninstall Susato** を実行して **Remove** を押します。
- **Windows**: **設定 > アプリ > インストールされているアプリ** で **Susato Desktop Companion** を探し、アンインストールします。

</details>

<details>
<summary><b>Codexで使っている場合</b></summary>

1. Codexアプリでは、**設定 > pets** で別のキャラクターを選びます。ターミナルでは`/pets off`と入力します。
2. ホームフォルダーの`.codex/pets`フォルダーにある`susato`フォルダーを削除します。

</details>

## 次のキャラクター

次は、成歩堂 みぬきが登場する予定です。

<p align="center">
<img src="docs/previews/trucy.webp" width="520" alt="みぬきが、包みから出てきたぼうしクンに自分のシルクハットをかぶせるマジック">
</p>

## ありがとうございます

寿沙都を迎えてくださり、ありがとうございます。寿沙都と過ごす時間が少しでも楽しくなったら、⭐ スターを付けていただけるとうれしいです。ほかの『逆転裁判』ファンの方にも届きやすくなります。

## Credits and licence

Susato Mikotoba (御琴羽 寿沙都) is a character from *The Great Ace Attorney Chronicles*, part of CAPCOM's *Ace Attorney* series.

The code is under the [MIT licence](LICENSE). It doesn't cover Susato or her pictures.

To change the code or build the app yourself, see the [development guide](docs/DEVELOPMENT.md).
