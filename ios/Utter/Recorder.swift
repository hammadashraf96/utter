import AVFoundation

/// Records the microphone to a 16 kHz mono WAV file, the format Whisper expects.
final class Recorder {
    private var recorder: AVAudioRecorder?
    private(set) var fileURL = FileManager.default.temporaryDirectory.appendingPathComponent("utter-dictation.wav")

    var isRecording: Bool { recorder?.isRecording ?? false }

    /// Current input level 0...1 for the on-screen meter.
    var level: Float {
        guard let r = recorder, r.isRecording else { return 0 }
        r.updateMeters()
        let db = r.averagePower(forChannel: 0)          // -160 ... 0 dB
        return max(0, min(1, (db + 50) / 50))
    }

    static func requestPermission() async -> Bool {
        await AVAudioApplication.requestRecordPermission()
    }

    func start() throws {
        let session = AVAudioSession.sharedInstance()
        try session.setCategory(.playAndRecord, mode: .measurement, options: [.defaultToSpeaker, .allowBluetooth])
        try session.setActive(true)
        try? FileManager.default.removeItem(at: fileURL)
        let settings: [String: Any] = [
            AVFormatIDKey: kAudioFormatLinearPCM,
            AVSampleRateKey: 16_000,
            AVNumberOfChannelsKey: 1,
            AVLinearPCMBitDepthKey: 16,
            AVLinearPCMIsFloatKey: false,
            AVLinearPCMIsBigEndianKey: false,
        ]
        let r = try AVAudioRecorder(url: fileURL, settings: settings)
        r.isMeteringEnabled = true
        guard r.record() else { throw NSError(domain: "Utter", code: 1, userInfo: [NSLocalizedDescriptionKey: "Could not start recording"]) }
        recorder = r
    }

    /// Stops and returns the recording length in seconds.
    @discardableResult
    func stop() -> TimeInterval {
        let duration = recorder?.currentTime ?? 0
        recorder?.stop()
        recorder = nil
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
        return duration
    }
}
