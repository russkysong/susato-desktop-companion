<div align="center">

<img src="docs/previews/portrait.png" width="340" alt="Портрет Сусато тушью">

# Susato Desktop Companion

Сусато Микотоба (御琴羽 寿沙都) из *The Great Ace Attorney* у вас на рабочем столе.

[English](README.md) · [한국어](README.ko.md) · **Русский** · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

[Установка](#установка) · [Меню](#меню) · [Codex](#сусато-в-codex)

<img src="docs/previews/desktop.webp" width="840" alt="Сусато на рабочем столе Mac: читает книгу, садится и снова встает">

</div>

Сусато стоит на экране, пока вы заняты своими делами. Писать код она не поможет, зато всегда рядом. Иногда погуляет, выпьет чаю или откроет книгу. Вот и все.

<p align="center">
<img src="docs/previews/motions/walk.webp" width="150" alt="Сусато идет">
<img src="docs/previews/motions/sit.webp" width="150" alt="Сусато садится">
<img src="docs/previews/motions/tea.webp" width="150" alt="Сусато пьет чай">
<img src="docs/previews/motions/read.webp" width="150" alt="Сусато читает">
<img src="docs/previews/motions/think.webp" width="150" alt="Сусато задумалась">
<img src="docs/previews/motions/yawn.webp" width="150" alt="Сонная Сусато">
<img src="docs/previews/motions/big-yawn.webp" width="150" alt="Сусато зевает">
<img src="docs/previews/motions/smile.webp" width="150" alt="Сусато улыбается">
<img src="docs/previews/motions/giggle.webp" width="150" alt="Сусато хихикает">
<img src="docs/previews/motions/delighted.webp" width="150" alt="Сусато в восторге">
<img src="docs/previews/motions/determined.webp" width="150" alt="Сусато полна решимости">
<img src="docs/previews/motions/surprised.webp" width="150" alt="Сусато удивлена">
<img src="docs/previews/motions/worry.webp" width="150" alt="Сусато волнуется">
</p>

## Установка

Выберите систему.

<details open>
<summary><b>Mac</b></summary>

Нужна macOS 14 или новее.

1. Откройте **Терминал**: нажмите Command+Пробел, введите `Терминал` и нажмите Return.
2. Вставьте команду и нажмите Return.

   ```bash
   curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
   ```

Если нет Python или инструментов разработчика Apple, сначала откроется их установка. Потом внизу экрана появится Сусато. Вот [сам скрипт](install.sh).

</details>

<details>
<summary><b>Windows</b></summary>

1. Поставьте [Python](https://www.python.org/downloads/) 3.12 или новее.
2. Вверху этой страницы нажмите **Code**, потом **Download ZIP**.
3. Распакуйте архив и откройте папку с `install.py`.
4. Нажмите правой кнопкой на пустое место и выберите **Открыть в Терминале**.
5. Введите команду и нажмите Enter.

   ```bash
   py install.py
   ```

</details>

<details>
<summary><b>Linux</b></summary>

Нужны Python 3.12 или новее и Git.

```bash
curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
```

</details>

<details>
<summary><b>Установщик без Python (не рекомендую)</b></summary>

Он не зарегистрирован в Apple и Microsoft, поэтому при первом запуске может быть предупреждение.

- **Mac:** откройте [Susato для Mac](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Mac.dmg) и перетащите **Susato Desktop Companion** в **Applications**. Если macOS не дает его открыть, нажмите **Готово**, откройте **Системные настройки > Конфиденциальность и безопасность** и нажмите **Все равно открыть**.
- **Windows:** откройте [Susato для Windows](https://github.com/russkysong/susato-desktop-companion/releases/latest/download/Susato-Windows-Setup.exe). Если увидите синее предупреждение, нажмите **Подробнее**, потом **Выполнить в любом случае**.

</details>

Если ставили через терминал или из ZIP, не удаляйте папку `susato-desktop-companion`: без нее Сусато не запустить.

## Меню

Нажмите на Сусато правой кнопкой. Можно и через ее значок в строке меню или на панели задач.

<p align="center"><img src="docs/previews/menu.webp" width="640" alt="Правая кнопка на Сусато, затем Motions и Drink tea, и она пьет чай"></p>

- **Hide 1 hour:** уйдет на час и сама вернется.
- **Motions:** выберите движение, и она его покажет.
- **Tea break:** 25 или 50 минут вы работаете, а она читает или думает. Потом нажмите на нее, и у вас обоих перерыв на чай. А можно без таймера: она просто будет пить чай каждый час или каждые 2 часа.
- **Half size:** Сусато станет вдвое меньше.
- **Start at login:** включили компьютер, и она уже на экране.

Чтобы вернуть ее после **Quit**:

- **Mac и Linux:** откройте терминал и введите `python3 ~/susato-desktop-companion/install.py`.
- **Windows:** откройте терминал в папке Сусато и введите `py install.py`.
- **Если ставили через установщик:** откройте ее из «Программ» или меню «Пуск».

## Сусато в Codex

Если вы пользуетесь Codex, Сусато можно добавить и туда, через «pets». Ставить Susato Desktop Companion для этого не нужно.

<p align="center">
<img src="docs/previews/codex/working-ru.webp" width="132" alt="Codex работает: Сусато в Codex">
<img src="docs/previews/codex/reviewing-ru.webp" width="132" alt="Codex проверяет: Сусато в Codex">
<img src="docs/previews/codex/waiting-ru.webp" width="132" alt="Codex ждет ответа: Сусато в Codex">
<img src="docs/previews/codex/done-ru.webp" width="132" alt="Codex закончил: Сусато в Codex">
<img src="docs/previews/codex/stuck-ru.webp" width="132" alt="У Codex что-то не так: Сусато в Codex">
</p>

Движения там не такие плавные: Codex разрешает лишь несколько картинок на каждое.

### Скачать для Codex

На Mac и Linux вставьте команду в терминал и нажмите Return. Файлы сразу попадут в папку `pets`.

```bash
curl -fsSL --create-dirs --output-dir ~/.codex/pets/susato -O "https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/assets/codex/susato/{pet.json,spritesheet.png}"
```

Потом выберите Сусато.

- **Приложение Codex:** откройте **Настройки > pets**, выберите Susato и напишите `/pet` в чате. Если ее нет в списке, нажмите **Обновить**.
- **Терминал:** введите `/pets` в Codex и выберите Susato.

<details>
<summary><b>Windows или без терминала</b></summary>

1. Откройте [pet.json](assets/codex/susato/pet.json) и нажмите кнопку загрузки справа над файлом. Так же скачайте [spritesheet.png](assets/codex/susato/spritesheet.png).
2. В домашней папке (в Windows это `C:\Users\имя пользователя`) откройте `.codex`, потом `pets`. Если папки `pets` нет, создайте ее. Если на Mac не видно `.codex`, нажмите `Command+Shift+.`
3. В `pets` создайте папку `susato` и положите туда оба файла.
4. Выберите Сусато, как описано выше.

</details>

## Удаление

<details open>
<summary><b>Если ставили через терминал</b></summary>

1. В меню Сусато выключите **Start at login** и нажмите **Quit**.
2. Удалите папку `susato-desktop-companion`. На Mac и Linux она в домашней папке, в Windows — там, где вы распаковали архив.
3. Если настройки не нужны, удалите папку `.coding-pet` в домашней папке (в Windows это `C:\Users\имя пользователя`). Если на Mac ее не видно, нажмите `Command+Shift+.`

</details>

<details>
<summary><b>Если ставили через установщик</b></summary>

- **Mac:** снова откройте файл **Susato-Mac**, запустите **Uninstall Susato** и нажмите **Remove**.
- **Windows:** откройте **Параметры > Приложения > Установленные приложения**, найдите **Susato Desktop Companion**, нажмите на три точки и **Удалить**.

Настройки и **Start at login** тоже уйдут.

</details>

<details>
<summary><b>Если добавляли в Codex</b></summary>

1. В приложении Codex откройте **Настройки > pets** и выберите другого персонажа. Если Codex у вас в терминале, введите `/pets off` прямо в нем.
2. В домашней папке откройте `.codex`, потом `pets` и удалите папку `susato`.

</details>

## Кто следующий

Следующей будет Труси Райт (成歩堂 みぬき).

<p align="center">
<img src="docs/previews/trucy.webp" width="520" alt="Фокус Труси Райт: Мистер Хэт выскакивает из свертка, и она надевает на него свою шляпу">
</p>

## Спасибо

Если с Сусато ваш день стал немного приятнее, поставьте звезду ⭐. Так ее скорее найдут другие фанаты *Ace Attorney*.

## Credits and licence

Susato Mikotoba (御琴羽 寿沙都) is a character from *The Great Ace Attorney Chronicles*, part of CAPCOM's *Ace Attorney* series.

The code is under the [MIT licence](LICENSE). It doesn't cover Susato or her pictures.

To change the code or build the app yourself, see the [development guide](docs/DEVELOPMENT.md).
