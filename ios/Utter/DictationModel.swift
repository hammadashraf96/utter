import SwiftUI
import UIKit

@MainActor
final class DictationModel: ObservableObject {
    enum Phase: Equatable { case loading, ready, recording, working, failed(String) }

    @Published var phase: Phase = .loading
    @Published var level: Float = 0
    @Published var lastText = ""
    @Published var note: String?
    /// True when this dictation was started from the Utter keyboard: the result goes back to it.
    @Published var fromKeyboard = false
    @Published var history: [String] = UserDefaults.standard.stringArray(forKey: "history") ?? []

    // Settings, persisted in UserDefaults (@Published so the UI updates when they change)
    @Published var mode = UserDefaults.standard.string(forKey: "mode") ?? "local" {          // "local" or "claude"
        didSet { UserDefaults.standard.set(mode, forKey: "mode") }
    }
    @Published var claudeModel = UserDefaults.standard.string(forKey: "claudeModel") ?? ClaudePolish.defaultModel {
        didSet { UserDefaults.standard.set(claudeModel, forKey: "claudeModel") }
    }
    @Published var whisperModel = UserDefaults.standard.string(forKey: "whisperModel") ?? "" {  // empty = recommended
        didSet { UserDefaults.standard.set(whisperModel, forKey: "whisperModel") }
    }
    @Published var keepHistory = UserDefaults.standard.object(forKey: "keepHistory") as? Bool ?? true {
        didSet { UserDefaults.standard.set(keepHistory, forKey: "keepHistory") }
    }

    private let recorder = Recorder()
    private let transcriber = Transcriber()
    private var meterTimer: Timer?
    private var startPending = false

    func loadModel() async {
        phase = .loading
        do {
            try await transcriber.load(model: whisperModel.isEmpty ? nil : whisperModel)
            phase = .ready
            if startPending { startPending = false; await start() }
        } catch {
            phase = .failed("Couldn't load the speech model: \(error.localizedDescription)")
        }
    }

    /// utter://record opens the app from the keyboard and starts recording straight away.
    func handle(url: URL) {
        guard url.scheme == "utter", url.host == "record" else { return }
        fromKeyboard = true
        if phase == .ready { Task { await start() } } else { startPending = true }
    }

    func toggle() async {
        switch phase {
        case .recording: await stop()
        case .ready, .failed: await start()
        default: break
        }
    }

    func start() async {
        guard await Recorder.requestPermission() else {
            phase = .failed("Microphone access is off. Turn it on in Settings > Utter.")
            return
        }
        do {
            try recorder.start()
            note = nil
            phase = .recording
            UIImpactFeedbackGenerator(style: .medium).impactOccurred()
            meterTimer = Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { [weak self] _ in
                Task { @MainActor in self?.level = self?.recorder.level ?? 0 }
            }
        } catch {
            phase = .failed("Couldn't start recording: \(error.localizedDescription)")
        }
    }

    func cancel() {
        meterTimer?.invalidate(); level = 0
        recorder.stop()
        phase = .ready
    }

    func stop() async {
        meterTimer?.invalidate(); level = 0
        let seconds = recorder.stop()
        UIImpactFeedbackGenerator(style: .light).impactOccurred()
        guard seconds >= 0.3 else { phase = .ready; return }
        phase = .working
        do {
            let raw = try await transcriber.transcribe(fileAt: recorder.fileURL)
            var text = Cleanup.clean(raw)
            if mode == "claude", !text.isEmpty {
                let outcome = await ClaudePolish.polish(text, apiKey: Keychain.read(), model: claudeModel)
                text = outcome.text
                note = outcome.note
            }
            finish(with: text)
        } catch {
            phase = .failed("Transcription failed: \(error.localizedDescription)")
        }
    }

    private func finish(with text: String) {
        lastText = text
        phase = .ready
        guard !text.isEmpty else { note = "Didn't catch anything. Try again."; return }
        if fromKeyboard {
            SharedStore.setPending(text + " ")
            note = "Ready. Tap ◀ in the top-left corner to go back. The Utter keyboard will type it."
            fromKeyboard = false
        } else {
            UIPasteboard.general.string = text
            note = "Copied to clipboard."
        }
        if keepHistory {
            history.insert(text, at: 0)
            history = Array(history.prefix(50))
            UserDefaults.standard.set(history, forKey: "history")
        }
        UINotificationFeedbackGenerator().notificationOccurred(.success)
    }

    func clearHistory() {
        history = []
        UserDefaults.standard.removeObject(forKey: "history")
    }
}
