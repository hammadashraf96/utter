import SwiftUI
import UIKit

/// The Utter keyboard. iOS doesn't allow keyboards to use the microphone, so the mic key opens the
/// Utter app to record; when you come back, the keyboard types the cleaned text for you.
final class KeyboardViewController: UIInputViewController {
    private var host: UIHostingController<KeyboardView>?
    private var pollTimer: Timer?
    private let state = KeyboardState()

    override func viewDidLoad() {
        super.viewDidLoad()
        state.needsGlobe = needsInputModeSwitchKey
        state.hasFullAccess = hasFullAccess
        let view = KeyboardView(
            state: state,
            onMic: { [weak self] in self?.openApp() },
            onSpace: { [weak self] in self?.textDocumentProxy.insertText(" ") },
            onReturn: { [weak self] in self?.textDocumentProxy.insertText("\n") },
            onDelete: { [weak self] in self?.textDocumentProxy.deleteBackward() },
            onGlobe: { [weak self] in self?.advanceToNextInputMode() }
        )
        let host = UIHostingController(rootView: view)
        host.view.backgroundColor = .clear
        host.view.translatesAutoresizingMaskIntoConstraints = false
        addChild(host)
        self.view.addSubview(host.view)
        NSLayoutConstraint.activate([
            host.view.leadingAnchor.constraint(equalTo: self.view.leadingAnchor),
            host.view.trailingAnchor.constraint(equalTo: self.view.trailingAnchor),
            host.view.topAnchor.constraint(equalTo: self.view.topAnchor),
            host.view.bottomAnchor.constraint(equalTo: self.view.bottomAnchor),
            host.view.heightAnchor.constraint(equalToConstant: 216),
        ])
        host.didMove(toParent: self)
        self.host = host

        SharedStore.observeDarwinNotification(SharedStore.resultNotification)
        NotificationCenter.default.addObserver(self, selector: #selector(insertPending),
                                               name: Notification.Name(SharedStore.resultNotification), object: nil)
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        state.hasFullAccess = hasFullAccess
        insertPending()
        // Fallback in case the cross-process notification is missed while suspended.
        pollTimer = Timer.scheduledTimer(withTimeInterval: 0.7, repeats: true) { [weak self] _ in self?.insertPending() }
    }

    override func viewWillDisappear(_ animated: Bool) {
        super.viewWillDisappear(animated)
        pollTimer?.invalidate()
    }

    @objc private func insertPending() {
        guard hasFullAccess, let text = SharedStore.takePending() else { return }
        textDocumentProxy.insertText(text)
        state.status = "Inserted ✓"
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [weak self] in self?.state.status = nil }
    }

    /// Opens utter://record. Keyboards have no public API for this; walking the responder chain to the
    /// app object is the common workaround (needs APPLICATION_EXTENSION_API_ONLY = NO in project.yml).
    private func openApp() {
        guard hasFullAccess else { state.status = "Turn on Allow Full Access for Utter first"; return }
        guard let url = URL(string: "utter://record") else { return }
        var responder: UIResponder? = self
        while let r = responder {
            if let app = r as? UIApplication {
                app.open(url, options: [:], completionHandler: nil)
                state.status = "Opening Utter…"
                return
            }
            responder = r.next
        }
        state.status = "Open the Utter app to dictate"
    }
}

final class KeyboardState: ObservableObject {
    @Published var status: String?
    @Published var hasFullAccess = false
    @Published var needsGlobe = true
}

struct KeyboardView: View {
    @ObservedObject var state: KeyboardState
    let onMic: () -> Void, onSpace: () -> Void, onReturn: () -> Void, onDelete: () -> Void, onGlobe: () -> Void

    private let bg = Color(red: 0.043, green: 0.059, blue: 0.078)
    private let key = Color(red: 0.075, green: 0.102, blue: 0.137)
    private let cyan = Color(red: 0.133, green: 0.827, blue: 0.933)
    private let muted = Color(red: 0.576, green: 0.631, blue: 0.702)

    var body: some View {
        VStack(spacing: 10) {
            Text(state.status ?? (state.hasFullAccess ? "Tap the mic to dictate" : "Settings › Keyboards › Utter › Allow Full Access"))
                .font(.system(size: 12, design: .monospaced)).foregroundStyle(muted)
                .lineLimit(1).minimumScaleFactor(0.7)
            Button(action: onMic) {
                ZStack {
                    Circle().fill(key).frame(width: 92, height: 92)
                    Circle().stroke(cyan, lineWidth: 3).frame(width: 92, height: 92).shadow(color: cyan.opacity(0.5), radius: 10)
                    Image(systemName: "mic.fill").font(.system(size: 36, weight: .semibold)).foregroundStyle(cyan)
                }
            }
            .accessibilityLabel("Dictate with Utter")
            HStack(spacing: 8) {
                if state.needsGlobe { keyButton(systemImage: "globe", action: onGlobe).frame(width: 52) }
                keyButton(title: "space", action: onSpace)
                keyButton(systemImage: "delete.left", action: onDelete).frame(width: 60)
                keyButton(systemImage: "return", action: onReturn).frame(width: 60)
            }
            .frame(height: 44)
        }
        .padding(.horizontal, 8).padding(.vertical, 10)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(bg)
    }

    private func keyButton(title: String? = nil, systemImage: String? = nil, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Group {
                if let systemImage { Image(systemName: systemImage) } else { Text(title ?? "") }
            }
            .font(.system(size: 16, weight: .medium))
            .foregroundStyle(.white)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background(key, in: RoundedRectangle(cornerRadius: 8))
        }
    }
}
