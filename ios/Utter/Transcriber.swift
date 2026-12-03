import Foundation
import WhisperKit

/// On-device speech-to-text with WhisperKit (Core ML on the Neural Engine). Audio never leaves the phone.
actor Transcriber {
    private var pipe: WhisperKit?

    /// Loads (and on first use downloads) the model. `model` nil = WhisperKit's recommended model for this device.
    func load(model: String?) async throws {
        if pipe != nil { return }
        if let model, !model.isEmpty {
            pipe = try await WhisperKit(WhisperKitConfig(model: model))
        } else {
            pipe = try await WhisperKit()
        }
    }

    func transcribe(fileAt url: URL) async throws -> String {
        guard let pipe else { throw NSError(domain: "Utter", code: 2, userInfo: [NSLocalizedDescriptionKey: "Model not loaded"]) }
        let results = try await pipe.transcribe(audioPath: url.path)
        return results.map(\.text).joined(separator: " ").trimmingCharacters(in: .whitespacesAndNewlines)
    }
}
