# The Sims 4 Translator — Linux port

A tool that makes translating The Sims 4 mods (`.package`) easier, running **natively on Linux** (Qt 6)
with the same interface and features as the Windows version, plus AI translation and fixes for known bugs.

> Original project: **voky1** — <https://github.com/voky1/sims4-translator> (MIT). See [NOTICE.md](NOTICE.md).

## Features

**Translating**
- Open `.package`, `.stbl` and XML files — from the menu, by dragging them onto the window, or from the command line
  (`sims4-translator mod.package`).
- Edit window with search, placeholder highlighting (`{0.SimFirstName}`, `{M0.he}{F0.she}`, tags), comments and undo.
- Search and replace across all strings or only the not-yet-validated ones.
- Mark each string as *translated*, *work in progress* or *not validated*; a colored progress bar shows how far you are.
- Show or hide the ID, instance, group, original and comment columns; choose how lines are numbered.

**Automatic translation**
- **Google** (no key needed), **DeepL**, and **AI**: **Gemini**, **ChatGPT / OpenAI**, any OpenAI-compatible server
  (**DeepSeek, Grok, Groq, OpenRouter**, local **Ollama** or **LM Studio**) and **Claude**.
- Batch translation (line by line or multiline) with a log, a working **Stop** button, limited parallel requests and
  automatic waiting/retrying when a service answers *429 Too many requests* or *503*.
- AI engines are instructed to keep placeholders and tags intact.

**Dictionaries**
- Translations are saved in dictionaries and reused when new versions of a mod come out.
- Build dictionaries from the game's own strings (base game, expansion, game and stuff packs — up to EP21 / SP82),
  and use them for automatic translation.
- Windows `.dct` dictionaries work without conversion.

**Saving and exporting**
- Save the translation as a separate package, or write it straight into the mod (*Finalize package*, with automatic backup).
- Translate several mods at once and keep them together in a bundle.
- Export to `.stbl`, XML and the Deaderpool STBL editor XML format; import translations back.
- Original, high-bit or low-bit group; optional conflict-free saving.

**Linux integration**
- Finds your game folder and `Mods` folder automatically (Steam, Flatpak Steam, Steam libraries on other drives,
  Wine / Lutris / Heroic prefixes).
- Settings in `~/.config/sims4-translator`, dictionaries in `~/.local/share/sims4-translator` (portable mode available).
- Light and dark themes (follows your system on first run).
- Interface in English, Brazilian Portuguese, Russian, Polish, Spanish and Chinese; add your own language by dropping an
  XML file in `~/.config/sims4-translator/interface/`.

## Download and run (AppImage)

Download **The_Sims_4_Translator-x86_64.AppImage** from the [latest release](../../releases/latest).
No Python or build tools needed.

### Recommended: install it with Gear Lever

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
To update, download the new AppImage and open it with Gear Lever again.

### Or just run it

```bash
chmod +x The_Sims_4_Translator-x86_64.AppImage
./The_Sims_4_Translator-x86_64.AppImage
```

### If it doesn't start

- On X11 you may need the `libxcb-cursor` library — without it Qt exits silently:
  ```bash
  sudo apt install libxcb-cursor0        # Debian / Ubuntu / Mint
  sudo dnf install xcb-util-cursor       # Fedora
  sudo pacman -S xcb-util-cursor         # Arch / Manjaro
  ```
- If you get a FUSE error: `sudo apt install libfuse2`, or run it with `--appimage-extract-and-run`.

## License

MIT — see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md). Fonts: Roboto (Apache 2.0) and JetBrains Mono (OFL 1.1).
