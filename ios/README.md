# Utter for iPhone and Mac

This folder holds both Apple apps: the **iPhone app + keyboard** and a native **Mac menu bar app**. One Xcode project, shared Whisper, cleanup and Claude code.

## 🖥️ Mac menu bar app

Works like the Windows version: **hold Right Option ⌥ anywhere, speak, release**, and clean text is pasted into the focused app. It lives in the menu bar (no Dock icon); the icon shows the state.

1. Generate and open the project as below, select the **UtterMac** scheme, set your **Team**, and press **Run**.
2. Allow **Microphone** when asked.
3. Allow **Accessibility**: System Settings → Privacy & Security → Accessibility → turn on **Utter**. This is what lets it notice the hotkey in other apps and paste for you. The menu shows a button that takes you there.
4. Change the hotkey (Right Option, Right Command, Right Control or Fn), sounds, Whisper model and Claude key under **Settings…** in the menu.

Tips: pressing another key while holding the hotkey cancels (so ⌥-shortcuts still work). After rebuilding in Xcode, macOS may forget the Accessibility permission: toggle Utter off and on again in that list.
To keep it running, copy the built app to `/Applications` (Xcode → Product → Show Build Folder) and add it under System Settings → General → Login Items.

---

## 📱 iPhone app

The iOS version of Utter: tap, speak, and clean text is typed into any app.
Speech is transcribed **on the iPhone** with [WhisperKit](https://github.com/argmaxinc/argmax-oss-swift)
(Core ML on the Neural Engine). Claude polish is optional, the same as on desktop.

## How it works on iOS

iOS doesn't let keyboards use the microphone, so Utter has two parts:

```mermaid
sequenceDiagram
    participant K as Utter keyboard (in any app)
    participant A as Utter app
    K->>A: tap 🎙️ → opens utter://record
    A->>A: record → WhisperKit on-device → local cleanup (→ Claude polish)
    A-->>K: result saved to the shared App Group
    Note over A: you tap ◀ (top-left) to go back
    K->>K: types the text where your cursor was
```

You can also just open the Utter app and dictate. The result is copied to the clipboard.

## Build and run (on your Mac)

You need **Xcode 16+** and an iPhone on **iOS 17+**.

```bash
brew install xcodegen                       # one-time
git clone https://github.com/hammadashraf96/utter.git
cd utter/ios
xcodegen                                    # generates Utter.xcodeproj from project.yml
open Utter.xcodeproj
```

In Xcode:
1. Select the **Utter** target → **Signing & Capabilities** → choose your **Team** (your Apple ID works).
2. Do the same for the **UtterKeyboard** target.
3. If Xcode says the bundle ID or App Group is taken, change `com.hammadashraf96` in `project.yml`
   **and** the group name in `Shared/SharedStore.swift` to something unique, then run `xcodegen` again.
4. Plug in your iPhone, select it as the run destination, and press **Run** (⌘R).
   On the phone: Settings → General → VPN & Device Management → trust your developer certificate.

First launch downloads the speech model (WhisperKit picks the best one for your iPhone), so give it a minute on Wi-Fi.

> With a free Apple ID the app stops opening after **7 days**; press Run again to reinstall.
> The Apple Developer Program ($99/year) removes that limit and allows TestFlight.

## Turn on the keyboard

1. Settings → General → Keyboard → Keyboards → **Add New Keyboard…** → **Utter**
2. Tap **Utter** → turn on **Allow Full Access**. The keyboard needs this to receive text from the
   app through the shared App Group; it doesn't send anything anywhere.
3. In any app, hold or tap the 🌐 key to switch to Utter, then tap the mic.

## Claude polish

Open the app → ⚙️ → paste your API key (stored in the iOS Keychain), then pick **Claude polish**
at the bottom of the main screen. If Claude can't be reached, Utter uses the free local cleanup.

## Files

| File | Role |
|---|---|
| `project.yml` | XcodeGen spec: app + keyboard targets, App Group, WhisperKit package |
| `Utter/DictationModel.swift` | Record → transcribe → clean → polish → hand off |
| `Utter/Recorder.swift` | 16 kHz mono WAV recording with a level meter |
| `Utter/Transcriber.swift` | WhisperKit wrapper |
| `Utter/ClaudePolish.swift` | Optional Claude Messages API call with safe fallbacks |
| `Utter/ContentView.swift` | Main screen and settings |
| `UtterKeyboard/KeyboardViewController.swift` | The keyboard: mic key, space, delete, return, globe |
| `Shared/Cleanup.swift` | Free local cleanup (Swift port of `utter/cleanup.py`) |
| `Shared/SharedStore.swift` | App ↔ keyboard hand-off via App Group + Darwin notifications |
| `Mac/UtterMacApp.swift` | Mac menu bar UI and settings |
| `Mac/MacDictation.swift` | Mac hold-to-talk flow: record → transcribe → clean → polish → paste |
| `Mac/HotkeyMonitor.swift` | System-wide modifier-key monitor (needs Accessibility) |
| `Mac/MacSupport.swift` | Mac recorder, ⌘V paster, sounds |

## Known limits

- The keyboard opens the app through a workaround (iOS has no official API for it). It works for
  personal installs but could be rejected by App Store review.
- After dictating you tap ◀ to return; iOS doesn't let apps switch back automatically.
