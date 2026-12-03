import AppKit
import SwiftUI

/// Hold the hotkey anywhere on the Mac, speak, release: cleaned text is pasted into the focused app.
@MainActor
final class MacDictation: ObservableObject {
    enum Phase: Equatable { case loading, ready, recording, working, failed(String) }

    @Published var phase: Phase = .loading
    @Published var lastText = ""
    @Published var note: String?
    @Published var trusted = HotkeyMonitor.ensureTrusted(prompt: false)

    @Published var mode = UserDefaults.standard.string(forKey: "mode") ?? "local" {
        didSet { UserDefaults.standard.set(mode, forKey: "mode") }
    }
    @Published var claudeModel = UserDefaults.standard.string(forKey: "claudeModel") ?? ClaudePolish.defaultModel {
        didSet { UserDefaults.standard.set(claudeModel, forKey: "claudeModel") }
    }
    @Published var whisperModel = UserDefaults.standard.string(forKey: "whisperModel") ?? "" {
        didSet { UserDefaults.standard.set(whisperModel, forKey: "whisperModel") }
    }
    @Published var hotkey = HotkeyMonitor.Key(rawValue: UserDefaults.standard.integer(forKey: "hotkey")) ?? .rightOption {
        didSet { UserDefaults.standard.set(hotkey.rawValue, forKey: "hotkey"); monitor.key = hotkey }
    }
    @Published var sounds = UserDefaults.standard.object(forKey: "sounds") as? Bool ?? true {
        didSet { UserDefaults.standard.set(sounds, forKey: "sounds") }
    }

    private let recorder = MacRecorder()
    private let transcriber = Transcriber()
    private lazy var monitor = HotkeyMonitor(key: hotkey)
    private var trustTimer: Timer?

    var menuBarSymbol: String {
        switch phase {
        case .recording: "waveform.circle.fill"
        case .working: "ellipsis.circle"
        case .failed: "exclamationmark.circle"
        default: "waveform"
        }
    }

    func boot() async {
        monitor.onDown = { [weak self] in Task { @MainActor in await self?.start() } }
        monitor.onUp = { [weak self] in Task { @MainActor in await self?.stop() } }
        monitor.onOtherKey = { [weak self] in Task { @MainActor in self?.cancel() } }
        monitor.start()
        requestAccessibility()
        do {
            try await transcriber.load(model: whisperModel.isEmpty ? nil : whisperModel)
            phase = .ready
            if sounds { Sounds.start() }
        } catch {
            phase = .failed("Couldn't load the speech model: \(error.localizedDescription)")
        }
    }

    /// Prompts once, then re-checks every 2 s so the menu updates as soon as the user allows it.
    func requestAccessibility() {
        trusted = HotkeyMonitor.ensureTrusted(prompt: !trusted)
        trustTimer?.invalidate()
        guard !trusted else { return }
        trustTimer = Timer.scheduledTimer(withTimeInterval: 2, repeats: true) { [weak self] t in
            Task { @MainActor in
                guard let self else { t.invalidate(); return }
                self.trusted = HotkeyMonitor.ensureTrusted(prompt: false)
                if self.trusted { t.invalidate(); self.monitor.start() }
            }
        }
    }

    func start() async {
        guard phase == .ready || phaseIsFailed else { return }
        guard await MacRecorder.requestPermission() else {
            phase = .failed("Microphone access is off: System Settings › Privacy & Security › Microphone")
            if sounds { Sounds.error() }
            return
        }
        do {
            try recorder.start()
            phase = .recording
            if sounds { Sounds.start() }
        } catch {
            phase = .failed("Couldn't start recording: \(error.localizedDescription)")
        }
    }

    private var phaseIsFailed: Bool { if case .failed = phase { return true } else { return false } }

    func cancel() {
        guard phase == .recording else { return }
        recorder.stop()
        phase = .ready
    }

    func stop() async {
        guard phase == .recording else { return }
        let seconds = recorder.stop()
        guard seconds >= 0.3 else { phase = .ready; return }
        if sounds { Sounds.stop() }
        phase = .working
        do {
            let raw = try await transcriber.transcribe(fileAt: recorder.fileURL)
            var text = Cleanup.clean(raw)
            note = nil
            if mode == "claude", !text.isEmpty {
                let outcome = await ClaudePolish.polish(text, apiKey: Keychain.read(), model: claudeModel)
                text = outcome.text
                note = outcome.note
            }
            lastText = text
            if !text.isEmpty { Paster.paste(text + " ") }
            phase = .ready
        } catch {
            phase = .failed("Transcription failed: \(error.localizedDescription)")
            if sounds { Sounds.error() }
        }
    }

    func toggleMode() { mode = (mode == "local") ? "claude" : "local" }
}
