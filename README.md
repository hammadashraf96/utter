<p align="center"><img src="docs/banner.webp" alt="Utter: hold a key, speak, and clean text appears in any app" width="100%"></p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="Speech to text" src="https://img.shields.io/badge/speech--to--text-faster--whisper%20(local)-22d3ee">
  <img alt="Cost" src="https://img.shields.io/badge/cost-free-4ade80">
  <img alt="Claude" src="https://img.shields.io/badge/polish-Claude%20(optional)-d97757?logo=anthropic&logoColor=white">
  <img alt="Platforms" src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20iOS-555">
  <img alt="License" src="https://img.shields.io/badge/license-free%20for%20people%20%26%20small%20teams-b30b26">
</p>

**Utter** is a free, personal voice-dictation tool. Hold a key, say what you want to write, let go,
and clean text is typed into whatever app you're in: email, Slack, your editor, a browser form.

Speech recognition runs **on your own computer** with [faster-whisper](https://github.com/SYSTRAN/faster-whisper),
so it works offline and your voice never leaves the machine. When you want extra-polished wording,
flip a switch and **Claude** tidies the text before it's typed.

It's free for people and small teams. Companies of 4 or more [pay](#license).

**[Try it in your browser](https://hammadashraf96.github.io/utter/)**: hold a key, speak, and see your own words cleaned up. Whisper runs in the page, so your voice stays on your device.

## ✨ Features

| | |
|---|---|
| 🎙️ **Push to talk** | Hold **Right Ctrl**, speak, release. Text appears where your cursor is. |
| 🙌 **Hands-free** | **Ctrl + Alt + Space** starts dictation, press again to stop. **Esc** cancels. |
| 🧹 **Free local cleanup** | Removes "um", "uh", stutters ("I I think"), fixes spacing, capitals and punctuation. |
| 🗣️ **Spoken commands** | Say **"new line"**, **"new paragraph"**, or **"scratch that"** to drop what you just said. |
| ✍️ **Claude polish** *(optional)* | **Ctrl + Alt + M** switches to Claude for grammar and flow. Falls back to local cleanup if offline. |
| 📖 **Your vocabulary** | Hint words Whisper should expect (names, part numbers) and fix recurring mis-hearings. |
| 🟦 **Tray icon** | Sits next to the clock, not on the taskbar. Colour shows the state (cyan ready, pink recording, yellow working); hover to see your shortcuts. |
| 🪟 **Settings window** | Left-click the icon: change shortcuts by pressing them, pick a microphone and speech model, add your Claude key, edit vocabulary, start with Windows. No config files or terminal needed. |
| 🔒 **Private** | Audio stays local. History is a local file you can turn off. |

## 🔁 How it works

```mermaid
flowchart LR
    A["⌨️ Hold Right Ctrl"] --> B["🎙️ Record mic<br/>16 kHz mono"]
    B --> C["🧠 faster-whisper<br/>on your GPU / CPU"]
    C --> D["🧹 Local cleanup<br/>fillers · repeats · commands"]
    D --> E{"Mode"}
    E -- "local (free)" --> G
    E -- "claude" --> F["✍️ Claude polish"]
    F --> G["📋 Paste into the<br/>focused app"]
    G --> H[("📜 Local history<br/>optional")]
```

## 📱 iPhone and 🖥️ native Mac app

- **iPhone:** an app plus an **Utter keyboard** that types your dictation into any app, with Whisper running on the phone.
- **Mac:** a native menu bar app. Hold **Right Option**, speak, release; Whisper runs on Apple silicon via WhisperKit.

Both build from one Xcode project: see **[ios/README.md](ios/README.md)**. (The Python version below also runs on macOS.)

## 🚀 Install (Windows)

### Download (easiest, no Python)

1. Download **`Utter-…-windows-x64.zip`** from the [latest release](https://github.com/hammadashraf96/utter/releases/latest).
2. Extract it, keep the `Utter` folder somewhere permanent, and double-click **`Utter.exe`**.
   If Windows says *"Windows protected your PC"* (the app isn't code-signed), click **More info → Run anyway**.
3. Turn on **Start with Windows** in Settings if you want it running all the time.

The download runs on the CPU. For NVIDIA GPU speed, install from source instead.

### From source

1. Install **Python 3.11+** from [python.org](https://www.python.org/downloads/) (tick "Add python.exe to PATH").
2. In a terminal:
   ```powershell
   git clone https://github.com/hammadashraf96/utter.git
   cd utter
   py -m pip install .
   ```
3. Optional, for an NVIDIA GPU (much faster transcription):
   ```powershell
   py -m pip install ".[gpu]"
   ```
   If the GPU libraries can't be found, Utter says so in its log and **falls back to the CPU automatically**,
   so it always works. See faster-whisper's [GPU notes](https://github.com/SYSTRAN/faster-whisper#gpu) if you want to troubleshoot.
4. Run it:
   ```powershell
   utter
   ```
   Utter starts without a console window. Its icon appears next to the clock, and the first start
   downloads the Whisper model (about 250 MB for `small.en`). When the icon turns cyan and you hear a
   beep, hold **Right Ctrl** and talk.

**Using it:**

| On the tray icon | What happens |
|---|---|
| Hover | Shows the state, the cleanup mode and your shortcuts |
| Left-click | Opens **Settings** |
| Right-click | Menu: Settings, Change shortcuts, History, Local / Claude, Pause Utter, Start with Windows, Quit |

<p align="center">
  <img src="docs/screenshots/tray-tooltip.png" alt="Utter's cyan waveform icon next to the Windows clock, with its tooltip: Utter · Ready · Local cleanup, Hold Right Ctrl: talk, Ctrl+Alt+Space: hands-free, Ctrl+Alt+M: switch mode" width="390"><br>
  <sub>Utter lives next to the clock, not on the taskbar. Hover to see your shortcuts</sub>
</p>

<table>
  <tr>
    <td align="center" valign="top" width="40%">
      <img src="docs/screenshots/tray-menu.png" alt="Utter's right-click tray menu: status, Settings, Change shortcuts, History, Local cleanup or Claude polish, Pause Utter, Start with Windows, Quit Utter" width="227"><br>
      <sub>Right-click menu</sub>
    </td>
    <td align="center" valign="top" width="60%">
      <img src="docs/screenshots/settings-shortcuts.png" alt="Utter Settings window, Shortcuts tab: push to talk set to Right Ctrl, hands-free to Ctrl+Alt+Space, switch mode to Ctrl+Alt+M, each with a Change button" width="473"><br>
      <sub>Left-click: Settings. Click <b>Change…</b> and press the keys you want</sub>
    </td>
  </tr>
</table>

<details>
<summary><b>More screenshots</b>: every Settings tab, recording a shortcut, History</summary>
<br>

| | |
|:---:|:---:|
| <img src="docs/screenshots/settings-speech.png" alt="Speech tab: language set to Urdu in English letters, speech model switched to small, with a note explaining the switch" width="400"><br><sub>Speech: language, model, microphone, GPU / CPU</sub> | <img src="docs/screenshots/settings-cleanup.png" alt="Cleanup tab: local cleanup or Claude polish, Claude model, API key field with a link to get a key" width="400"><br><sub>Cleanup: local or Claude, API key</sub> |
| <img src="docs/screenshots/settings-vocabulary.png" alt="Vocabulary tab: words to expect, and fixes written as what Whisper writes = what you want" width="400"><br><sub>Vocabulary: words to expect and fixes</sub> | <img src="docs/screenshots/settings-general.png" alt="General tab: beep, restore clipboard, keep history, start with Windows, and buttons for history, log and settings file" width="400"><br><sub>General: sounds, clipboard, history, start-up</sub> |
| <img src="docs/screenshots/record-shortcut.png" alt="Press a shortcut dialog waiting for a key combination" width="384"><br><sub>Recording a new shortcut</sub> | <img src="docs/screenshots/history.png" alt="History window listing recent dictations with time, mode and text, and Copy and Clear history buttons" width="400"><br><sub>History: double-click to copy</sub> |

</details>

Problems (no microphone, model still loading, Claude unreachable) show up as Windows notifications.
For troubleshooting, `utter-console` runs it with the log in the terminal; the log is also in
Settings → General → **Open log**.

**macOS / Linux:** same steps with `pip install .`. On macOS, allow your terminal under
System Settings → Privacy & Security → **Accessibility** and **Microphone**.

## 🌍 Languages and Roman Urdu

Settings → **Speech** → **Language** lists all 100 languages Whisper knows. Picking one switches to a
model that understands it (the `.en` models are English-only); the model downloads once, then works offline.

| Language setting | You say | Utter types |
|---|---|---|
| English | "what's up" | What's up? |
| Urdu (اردو) | "kya haal hai" | کیا حال ہے؟ |
| **Urdu in English letters** | "kya haal hai" | Kya haal hai? |

**Roman Urdu** isn't a Whisper language, so Utter runs Whisper in English mode with a Roman Urdu example
as its prompt, which makes it write what it hears in Latin letters. Now and then Whisper translates a
sentence to English instead; Utter notices (the words read as English while Whisper's own detector says
the speech was Urdu) and redoes that sentence through Hindi, whose Devanagari spelling converts cleanly to
Roman letters. English sentences you say on purpose stay English. On 30 Google FLEURS Urdu clips this gave
Roman Urdu for all 30 with the `small` model. Claude polish, when on, keeps it in Roman Urdu and tidies spelling.

The free local cleanup follows the language: English gets filler, stutter and capital fixes; Urdu keeps
its deliberate repeats ("dheere dheere") and gets "۔" at the end; "new line" / "nayi line" / "نئی لائن"
work in both Urdu modes; other languages get spacing and your vocabulary fixes only.

For Urdu, `small` runs on any PC; `medium` or `large-v3-turbo` are more accurate (best with an NVIDIA GPU).

<table>
  <tr>
    <td align="center" valign="top" width="45%">
      <img src="docs/screenshots/language-list.png" alt="Language list in Settings: English, Urdu, Urdu in English letters (Kya haal hai?) and Detect automatically at the top, then every other language" width="355"><br>
      <sub>Urdu and Roman Urdu at the top of the language list</sub>
    </td>
    <td align="center" valign="top" width="55%">
      <img src="docs/screenshots/history-urdu.png" alt="History window showing the same Urdu sentences typed in Urdu script and in Roman Urdu" width="440"><br>
      <sub>Real results from Urdu test recordings (Google FLEURS) in both Urdu modes</sub>
    </td>
  </tr>
</table>

## ✍️ Claude polish mode

1. Get an API key at [console.anthropic.com](https://console.anthropic.com).
2. Left-click the tray icon → **Cleanup** tab → paste the key → **Save**. It's stored in Windows
   Credential Manager, not in a file. (An `ANTHROPIC_API_KEY` environment variable also works.)
3. Press **Ctrl + Alt + M** (or use the tray menu) to switch between **local** and **claude**.

Claude is told to treat your dictation strictly as text to clean: it won't answer questions or follow
instructions that happen to be in what you said. If the API is unreachable or declines, Utter types the
locally cleaned text instead. The model is picked in Settings → Cleanup (`claude-opus-5-5` by default;
`claude-haiku-5-5` is faster and cheaper).

## ⚙️ Settings

Change everything from the **Settings** window (left-click the tray icon); changes apply right away.
They're saved to `~/.utter/config.toml` (Windows: `C:\Users\<you>\.utter\config.toml`), which you
can also edit by hand and then restart Utter:

```toml
[hotkeys]
push_to_talk = "ctrl_r"            # or alt_r, f8, f9, caps_lock ...
hands_free   = "<ctrl>+<alt>+<space>"
toggle_mode  = "<ctrl>+<alt>+m"

[whisper]
model    = "small.en"              # base.en on CPU-only machines; large-v3 for best accuracy
device   = "auto"                  # GPU if available, else CPU
language = "en"

[cleanup]
mode = "local"                     # or "claude"

[vocabulary]
hints = ["Claude", "ESP32", "GitHub"]

[vocabulary.replace]
"git hub" = "GitHub"
```

## 🧪 Development

```bash
python -m unittest discover -s tests -v
```

| File | Role |
|---|---|
| `utter/app.py` | Hotkeys, state, worker thread, start-up |
| `utter/tray.py` | Tray icon, tooltip and menu |
| `utter/gui.py` | Settings and History windows (Tkinter) |
| `utter/shortcuts.py` | Shortcut names and recording |
| `utter/winutil.py` | Start with Windows, single instance, tray placement |
| `utter/recorder.py` | Microphone capture |
| `utter/transcriber.py` | faster-whisper with automatic GPU → CPU fallback |
| `utter/cleanup.py` | Free local cleanup rules, per language |
| `utter/languages.py` | Language list, Roman Urdu prompt and English-translation check |
| `utter/roman.py` | Devanagari → Roman Urdu letters (fallback for Roman Urdu mode) |
| `utter/polish.py` | Optional Claude polish with safe fallbacks |
| `utter/output.py` | Clipboard paste into the focused app, beeps |
| `utter/config.py` | Settings file and Claude key storage |
| `packaging/windows/` | Builds `Utter.exe` with PyInstaller (`py packaging/windows/build.py`) |
| `docs/` | The website. `docs/clean.js` copies the rules in `utter/cleanup.py`; `tests/test_site_cleanup.py` checks they agree. `node --test tests/*.mjs` checks the rest |
| `.github/workflows/release-windows.yml` | Pushing a `v*` tag builds `Utter.exe` and publishes the release |

## ⚠️ Notes

- Utter listens for global hotkeys and pastes text, which is what dictation needs, but some
  **corporate security tools flag keyboard hooks**. Run it on your own computer.
- Holding the push-to-talk key and pressing another key (like Ctrl + C) cancels recording, so normal shortcuts keep working.

## Credits

The website's design, drawings, animation and code are my own. It uses these, under their own licenses:

- Fonts: [Bagel Fat One](https://fonts.google.com/specimen/Bagel+Fat+One) and [Radio Canada Big](https://fonts.google.com/specimen/Radio+Canada+Big), both SIL Open Font License (texts in `docs/fonts/`)
- Speech recognition: OpenAI's [Whisper](https://github.com/openai/whisper) models, run by [faster-whisper](https://github.com/SYSTRAN/faster-whisper) in the app and by [Transformers.js](https://github.com/huggingface/transformers.js) on the website

## License

© 2026 Hammad Ashraf. Free for a person or freelancer (paid work included), a company of 3 people or fewer, and a nonprofit. A company of 4 or more needs a license: $25 a month for each person who uses it, no minimum. [Write to buy one](https://hammadashraf96.github.io/#contact). The full terms are in [LICENSE](LICENSE). Copies released earlier under the MIT License stay under it.

<sub>Utter is an independent project and isn't affiliated with any commercial dictation product.</sub>
