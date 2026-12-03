<p align="center"><img src="docs/banner.svg" alt="Utter: hold a key, speak, and clean text appears in any app" width="100%"></p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="Speech to text" src="https://img.shields.io/badge/speech--to--text-faster--whisper%20(local)-22d3ee">
  <img alt="Cost" src="https://img.shields.io/badge/cost-free-4ade80">
  <img alt="Claude" src="https://img.shields.io/badge/polish-Claude%20(optional)-d97757?logo=anthropic&logoColor=white">
  <img alt="Platforms" src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20iOS-555">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-yellow">
</p>

**Utter** is a free, personal voice-dictation tool. Hold a key, say what you want to write, let go,
and clean text is typed into whatever app you're in: email, Slack, your editor, a browser form.

Speech recognition runs **on your own computer** with [faster-whisper](https://github.com/SYSTRAN/faster-whisper),
so it works offline and your voice never leaves the machine. When you want extra-polished wording,
flip a switch and **Claude** tidies the text before it's typed.

## ✨ Features

| | |
|---|---|
| 🎙️ **Push to talk** | Hold **Right Ctrl**, speak, release. Text appears where your cursor is. |
| 🙌 **Hands-free** | **Ctrl + Alt + Space** starts dictation, press again to stop. **Esc** cancels. |
| 🧹 **Free local cleanup** | Removes "um", "uh", stutters ("I I think"), fixes spacing, capitals and punctuation. |
| 🗣️ **Spoken commands** | Say **"new line"**, **"new paragraph"**, or **"scratch that"** to drop what you just said. |
| ✍️ **Claude polish** *(optional)* | **Ctrl + Alt + M** switches to Claude for grammar and flow. Falls back to local cleanup if offline. |
| 📖 **Your vocabulary** | Hint words Whisper should expect (names, part numbers) and fix recurring mis-hearings. |
| 🟦 **Tray icon** | Colour shows the state (cyan ready, pink recording, yellow working); menu to switch mode or open settings. |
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

1. Install **Python 3.11+** from [python.org](https://www.python.org/downloads/) (tick "Add python.exe to PATH").
2. In a terminal:
   ```powershell
   git clone https://github.com/hammadashraf96/utter.git
   cd utter
   py -m pip install .
   ```
3. Optional extras:
   ```powershell
   py -m pip install ".[gpu]"      # NVIDIA GPU: much faster transcription
   py -m pip install ".[claude]"   # Claude polish mode
   ```
   If the GPU libraries can't be found, Utter says so in its log and **falls back to the CPU automatically**,
   so it always works. See faster-whisper's [GPU notes](https://github.com/SYSTRAN/faster-whisper#gpu) if you want to troubleshoot.
4. Run it:
   ```powershell
   utter
   ```
   The first start downloads the Whisper model (about 250 MB for `small.en`). When the tray icon turns
   cyan and you hear a beep, hold **Right Ctrl** and talk.

**Start with Windows:** press `Win + R`, type `shell:startup`, and put a shortcut to `utter` in that folder
(use `pythonw -m utter` as the target to run without a console window).

**macOS / Linux:** same steps with `pip install .`. On macOS, allow your terminal under
System Settings → Privacy & Security → **Accessibility** and **Microphone**.

## ✍️ Claude polish mode

1. Get an API key at [console.anthropic.com](https://console.anthropic.com) and set it once:
   ```powershell
   setx ANTHROPIC_API_KEY "sk-ant-..."
   ```
   Then open a new terminal.
2. Press **Ctrl + Alt + M** (or use the tray menu) to switch between **local** and **claude**.

Claude is told to treat your dictation strictly as text to clean: it won't answer questions or follow
instructions that happen to be in what you said. If the API is unreachable or declines, Utter types the
locally cleaned text instead. The model is set in the config (`claude-opus-5-5` by default;
`claude-haiku-5-5` is faster and cheaper).

## ⚙️ Settings

Created on first run at `~/.utter/config.toml` (Windows: `C:\Users\<you>\.utter\config.toml`).
Open it from the tray menu, edit, and restart Utter.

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
| `utter/app.py` | Hotkeys, state, worker thread, tray |
| `utter/recorder.py` | Microphone capture |
| `utter/transcriber.py` | faster-whisper with automatic GPU → CPU fallback |
| `utter/cleanup.py` | Free local cleanup rules |
| `utter/polish.py` | Optional Claude polish with safe fallbacks |
| `utter/output.py` | Clipboard paste into the focused app, beeps |
| `utter/config.py` | Settings file |

## ⚠️ Notes

- Utter listens for global hotkeys and pastes text, which is what dictation needs, but some
  **corporate security tools flag keyboard hooks**. Run it on your own computer.
- Holding the push-to-talk key and pressing another key (like Ctrl + C) cancels recording, so normal shortcuts keep working.

<sub>MIT licensed. Utter is an independent project and isn't affiliated with any commercial dictation product.</sub>
