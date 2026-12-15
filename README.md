# The Sims 4 Translator — Linux and Windows

A tool that makes translating The Sims 4 mods (`.package`) easier, running **natively on Linux and Windows** (Qt 6).
One code base: the features of the original 1.4, plus a reformulated **Horizon SaaS** interface (`S4TR.Library`) with live **White & Black themes**, animated transparent **Splash Screen**, integrated **TS4-Transcrypt**, **automatic updates**, and fixes for known bugs.

> Original project: **voky1** — <https://github.com/voky1/sims4-translator> (MIT). See [NOTICE.md](NOTICE.md).

## Features

**Interface & Themes (`S4TR.Library`)**
- Dedicated UI package **`S4TR.Library`** (`S4TR/Library/`), ported from the Horizon SaaS layout architecture:
  - [`palette.py`](S4TR/Library/palette.py) (`Palette`, `ChipColors`) — **White** (`light`) and **Black** (`dark`) theme palettes.
  - [`theme.py`](S4TR/Library/theme.py) (`S4Theme`) — live stylesheet and theme manager with instant White ↔ Black switching without restarting.
  - [`icons.py`](S4TR/Library/icons.py) (`S4Icons`, `S4IconLabel`, `render_icon`) — crisp vector SVG icons tinted dynamically for the active theme.
  - [`widgets.py`](S4TR/Library/widgets.py) (`HorizonPanel`, `HorizonKpiCard`, `HorizonNavButton`, `HorizonSearchBox`, `HorizonFlagChip`, `HorizonStatusPill`) — SaaS sidebar navigation, KPI counters, filter pills and status badges.
  - [`shell.py`](S4TR/Library/shell.py) (`HorizonShell`, `ShellParts`, `ShellStats`, `ToolAction`) — preserves the full Sims 4 Translator workflow (menubar, search bar + mode toggle, 5 validation filters, package/instance selectors, rounded `ColorBar`, and color-coded translation table).
- **Animated Transparent Splash Screen** (`windows/splash_window.py`): S2MO-style frameless transparent splash displaying the app icon, title and automatic version pill (`PORT_VERSION`), smoothly transitioning into the main window.
- Switch themes anytime via the **moon/sun icon** in the top-right header bar or *Options → Interface → Theme* (*Black* / *White*).

**Translating**
- Open `.package`, `.stbl`, XML and Sims 4 Studio JSON / `.binary` files — from the menu, by dragging them onto the window, or from the command line
  (`sims4-translator mod.package`).
- Edit window with search, placeholder highlighting (`{0.SimFirstName}`, `{M0.he}{F0.she}`, tags), comments and undo.
- Search and replace across all strings or only the not-yet-validated ones. The search is plain text; tick
  *Regular expression* to use patterns.
- Mark each string as *translated*, *work in progress* or *not validated*; a colored progress bar and top KPI cards track progress in real time.
- Show or hide the ID, instance, group, original and comment columns; choose how lines are numbered.

**Automatic translation**
- **Google** and **MyMemory** (no key needed), and **AI**: **Gemini**, **ChatGPT / OpenAI**, any OpenAI-compatible server
  (**DeepSeek, Grok, Groq, OpenRouter**, local **Ollama** or **LM Studio**) and **Claude**.
- Batch translation (line by line or multiline) with a log, a working **Stop** button, limited parallel requests and
  automatic waiting/retrying when a service answers *429 Too many requests* or *503*.
- Game variables and tags are protected (Google, MyMemory) or the engine is told to keep them (AI). A line
  whose variables changed anyway is marked *work in progress* so you can check it.
- Select several lines and press `Ctrl+T` to translate just those.

**Automatic Updates (`utils/updater.py`)**
- Checks GitHub Releases (`GITHUB_REPO` in [`utils/constants.py`](utils/constants.py)) automatically on startup (configurable in *Options*) or manually via *Tools → Updates* / header update icon.
- One-click download & install inside the app for **Linux AppImage**, **Linux portable `.zip`** and **Windows `.zip`** builds. See [`CONTROLE_DE_VERSAO.txt`](CONTROLE_DE_VERSAO.txt) for version/release details.

**Dictionaries**
- Translations are saved in dictionaries and reused when new versions of a mod come out.
- Build dictionaries from the game's own strings (base game, expansion, game and stuff packs — up to EP21 / SP82),
  and use them for automatic translation.
- `.dct` dictionaries from the original program work without conversion.

**Saving and exporting**
- Save the translation as a separate package, or write it straight into the mod (*Finalize package*). Strings that only
  exist in the mod's current translation are kept, and an older backup is never overwritten.
- Translate several mods at once and keep them together in a bundle.
- Export to `.stbl`, XML, Deaderpool STBL editor XML, Sims 4 Studio JSON and binary — everything or only the
  selected lines; import translations back.
- Original, high-bit or low-bit group; optional conflict-free saving.

**System integration**
- Finds your game folder and `Mods` folder automatically. Linux: Steam, Flatpak Steam, libraries on other drives,
  Wine / Lutris / Heroic prefixes. Windows: EA app / Origin and Steam installs, and `Documents` even when it is in OneDrive.
- Settings and dictionaries — Linux: `~/.config/sims4-translator` and `~/.local/share/sims4-translator`.
  Windows: `%APPDATA%\sims4-translator`. Portable mode: create an empty file named `portable` next to the program.
- Black (`dark`) and White (`light`) themes.
- Interface in English, Brazilian Portuguese, Spanish, French, German, Italian, Polish, Russian, Ukrainian, Danish,
  Indonesian and Chinese (the newest messages are in English outside English and Portuguese). Add your own language by
  dropping an XML file in the `interface` folder inside the settings folder.

## Windows

Download **TheSims4Translator-windows-x64.zip** from the [releases page](../../releases), extract the whole folder and run
`TheSims4Translator.exe`. No Python needed.

- The program is not code-signed, so Windows SmartScreen may warn on first run (*More info → Run anyway*). Only do that
  for a file downloaded from this repository.
- Coming from the original program? Close it, copy its `dictionary` folder (and `prefs\config.xml` for your settings)
  next to `TheSims4Translator.exe`, and they are used directly. Keep a copy of the originals.
- If something fails, the details are written to `error.log` in the settings folder.

## Linux (AppImage or Portable `.zip`)

Download **The_Sims_4_Translator-x86_64.AppImage** (or **TheSims4Translator-linux-x64.zip**) from the [latest release](../../releases/latest).
No Python or build tools needed.

### Recommended for AppImage: install it with Gear Lever

[Gear Lever](https://flathub.org/apps/it.mijorus.gearlever) installs and manages AppImages: it adds the app to your
applications menu with its icon, and lets you update or remove it.

```bash
# 1. Install Flatpak if you don't have it (https://flatpak.org/setup/), e.g. on Ubuntu / Debian / Mint:
sudo apt install flatpak
flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo

# 2. Install Gear Lever
flatpak install flathub it.mijorus.gearlever
```

Then open the downloaded AppImage with Gear Lever (double-click it, or right-click → *Open with Gear Lever*) and press
**Unlock → Move to the app menu**. "The Sims 4 Translator" now appears in your applications menu.

### Or run directly

```bash
# AppImage
chmod +x The_Sims_4_Translator-x86_64.AppImage
./The_Sims_4_Translator-x86_64.AppImage

# Portable Linux .zip
unzip TheSims4Translator-linux-x64.zip
chmod +x TheSims4Translator/TheSims4Translator TheSims4Translator/Ts4Transcrypt TheSims4Translator/ts4transcrypt.sh
./TheSims4Translator/TheSims4Translator
```

### If it doesn't start

- On X11 you may need the `libxcb-cursor` library — without it Qt exits silently:
  ```bash
  sudo apt install libxcb-cursor0        # Debian / Ubuntu / Mint
  sudo dnf install xcb-util-cursor       # Fedora
  sudo pacman -S xcb-util-cursor         # Arch / Manjaro
  ```
- If you get a FUSE error: `sudo apt install libfuse2`, or run it with `--appimage-extract-and-run`.

## API keys & TS4-Transcrypt

The API keys you enter in *Options → Translators* (Gemini, OpenAI/compatible, Claude) are never stored in `config.xml`
as plain text: they are encrypted and saved separately in `<username>_Apikeys_Crypted.TS4CRYPT` next to `config.xml`.
The encryption key is derived from your OS username and computer name (no password required), so only the same user on
that same computer can decrypt it.

### Using TS4-Transcrypt inside the app (recommended)

You can inspect, copy or manage your encrypted keys directly inside **Sims 4 Translator**:

1. Click **Tools → TS4-Transcrypt** in the left sidebar, click the **key button** in the top-right header, or open *Options → Translators → TS4-Transcrypt*.
2. By default it loads the current user's `<username>_Apikeys_Crypted.TS4CRYPT` file (or click *Open file...* to inspect another `.TS4CRYPT` file).
3. Keys start masked (`••••`); click **Reveal keys** to toggle plain text visibility, use the **Copy** button next to any field, or use **Reset unreadable file** if a `.TS4CRYPT` file became corrupted or came from a different user/machine.
4. *Options → Translators* also includes per-field eye buttons to show/hide keys directly while editing.

### Using TS4-Transcrypt optionally via Terminal / CMD

You can also run **TS4-Transcrypt** standalone from a Linux terminal, Windows CMD/PowerShell, or from source:

```bash
# Linux (inside extracted portable folder, or ts4transcrypt-linux-x86_64.tar.gz)
./ts4transcrypt.sh                                     # auto-finds current user's .TS4CRYPT
./ts4transcrypt.sh --<username>_Apikeys_Crypted.TS4CRYPT
./ts4transcrypt.sh --masked                            # hides middle of keys
./ts4transcrypt.sh --json --masked                     # JSON output for scripts

# From source (Linux or Windows)
python3 tools/ts4transcrypt.py                         # auto-discovers current user's .TS4CRYPT
python3 tools/ts4transcrypt.py <file.TS4CRYPT>
python3 tools/ts4transcrypt.py --json [file.TS4CRYPT]
python3 tools/ts4transcrypt.py --help
```

```bat
REM Windows CMD / PowerShell (inside the extracted program folder)
Ts4transcrypt.bat
Ts4transcrypt.bat -<username>_Apikeys_Crypted.TS4CRYPT
Ts4transcrypt.bat --masked
Ts4transcrypt.bat --json --masked
```

> Just passing the filename works — TS4-Transcrypt looks for it automatically in the program's default settings
> folder. Decryption only succeeds under the same OS user and machine that created the file.

## Run from source & build packages

```bash
# Run from source
pip install -r requirements.txt
python main.py

# Run test suite
pip install pytest
python -m pytest -v
```

Ready-to-use packaging scripts on Linux (see [`COMO_GERAR_BUILDS.txt`](COMO_GERAR_BUILDS.txt) and [`CONTROLE_DE_VERSAO.txt`](CONTROLE_DE_VERSAO.txt)):

```bash
# Build AppImage (with integrated auto-updater + smoke test)
./gerar_appimage.sh

# Build portable .zip packages on Linux (Linux .zip + Windows .exe .zip via Wine)
./gerar_zips.sh            # builds both
./gerar_zips.sh --linux    # Linux portable .zip only
./gerar_zips.sh --windows  # Windows .exe portable .zip only (via Wine)
```

Or invoke the Python builders directly:

```bash
# Windows .exe (native Windows or Wine)
pip install -r requirements.txt "pyinstaller>=6.6,<7"
python tools/build_windows.py     # -> dist/TheSims4Translator-windows-x64.zip

# Linux AppImage
pip install -r requirements.txt "pyinstaller>=6.6,<7"
python tools/build_appimage.py    # -> dist/The_Sims_4_Translator-x86_64.AppImage
```

On GitHub, every push via [`.github/workflows/build.yml`](.github/workflows/build.yml) runs `pytest` on Linux and
Windows and builds both the Windows `.zip` and Linux AppImage artifacts. Pushing a tag such as `v1.4-port.2` publishes
them to a GitHub Release for the in-app auto-updater.

## License

MIT — see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md). Fonts: Roboto (Apache 2.0) and JetBrains Mono (OFL 1.1).
