import AppKit
import AVFoundation
import Carbon.HIToolbox

/// 16 kHz mono WAV recording (macOS has no AVAudioSession; AVAudioRecorder works directly).
final class MacRecorder {
    private var recorder: AVAudioRecorder?
    let fileURL = FileManager.default.temporaryDirectory.appendingPathComponent("utter-mac-dictation.wav")

    static func requestPermission() async -> Bool {
        switch AVCaptureDevice.authorizationStatus(for: .audio) {
        case .authorized: return true
        case .notDetermined: return await AVCaptureDevice.requestAccess(for: .audio)
        default: return false
        }
    }

    func start() throws {
        try? FileManager.default.removeItem(at: fileURL)
        let settings: [String: Any] = [
            AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 16_000, AVNumberOfChannelsKey: 1,
            AVLinearPCMBitDepthKey: 16, AVLinearPCMIsFloatKey: false, AVLinearPCMIsBigEndianKey: false,
        ]
        let r = try AVAudioRecorder(url: fileURL, settings: settings)
        guard r.record() else { throw NSError(domain: "Utter", code: 1, userInfo: [NSLocalizedDescriptionKey: "Could not start recording"]) }
        recorder = r
    }

    @discardableResult
    func stop() -> TimeInterval {
        let duration = recorder?.currentTime ?? 0
        recorder?.stop()
        recorder = nil
        return duration
    }
}

/// Puts text in the focused app: clipboard + synthetic ⌘V, then restores the old clipboard.
enum Paster {
    static func paste(_ text: String, restoreClipboard: Bool = true) {
        let pb = NSPasteboard.general
        let previous = restoreClipboard ? pb.string(forType: .string) : nil
        pb.clearContents()
        pb.setString(text, forType: .string)

        let src = CGEventSource(stateID: .combinedSessionState)
        let v = CGKeyCode(kVK_ANSI_V)
        let down = CGEvent(keyboardEventSource: src, virtualKey: v, keyDown: true)
        let up = CGEvent(keyboardEventSource: src, virtualKey: v, keyDown: false)
        down?.flags = .maskCommand
        up?.flags = .maskCommand
        down?.post(tap: .cghidEventTap)
        up?.post(tap: .cghidEventTap)

        if let previous {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) {
                pb.clearContents()
                pb.setString(previous, forType: .string)
            }
        }
    }
}

enum Sounds {
    static func play(_ name: String) { NSSound(named: NSSound.Name(name))?.play() }
    static func start() { play("Tink") }
    static func stop() { play("Pop") }
    static func error() { play("Basso") }
}
