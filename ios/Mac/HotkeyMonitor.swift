import AppKit

/// Watches a modifier key system-wide (hold to talk). Needs Accessibility permission.
final class HotkeyMonitor {
    enum Key: Int, CaseIterable, Identifiable {
        case rightOption = 61, rightCommand = 54, rightControl = 62, fn = 63
        var id: Int { rawValue }
        var label: String {
            switch self {
            case .rightOption: "Right Option ⌥"
            case .rightCommand: "Right Command ⌘"
            case .rightControl: "Right Control ⌃"
            case .fn: "Fn / 🌐"
            }
        }
        var flag: NSEvent.ModifierFlags {
            switch self {
            case .rightOption: .option
            case .rightCommand: .command
            case .rightControl: .control
            case .fn: .function
            }
        }
    }

    var key: Key
    var onDown: () -> Void = {}
    var onUp: () -> Void = {}
    var onOtherKey: () -> Void = {}       // any key pressed while holding = a shortcut, not dictation
    private var monitors: [Any] = []
    private var isDown = false

    init(key: Key) { self.key = key }

    func start() {
        stop()
        let flags: (NSEvent) -> Void = { [weak self] e in self?.handleFlags(e) }
        let keyDown: (NSEvent) -> Void = { [weak self] _ in
            guard let self, self.isDown else { return }
            self.onOtherKey()
        }
        // global = other apps are focused; local = Utter's own windows are focused
        if let m = NSEvent.addGlobalMonitorForEvents(matching: .flagsChanged, handler: flags) { monitors.append(m) }
        if let m = NSEvent.addGlobalMonitorForEvents(matching: .keyDown, handler: keyDown) { monitors.append(m) }
        if let m = NSEvent.addLocalMonitorForEvents(matching: .flagsChanged, handler: { flags($0); return $0 }) { monitors.append(m) }
    }

    func stop() {
        monitors.forEach(NSEvent.removeMonitor)
        monitors = []
        isDown = false
    }

    private func handleFlags(_ e: NSEvent) {
        guard Int(e.keyCode) == key.rawValue else {
            if isDown { onOtherKey() }   // another modifier joined in: treat as a shortcut
            return
        }
        let pressed = e.modifierFlags.contains(key.flag)
        if pressed, !isDown { isDown = true; onDown() }
        else if !pressed, isDown { isDown = false; onUp() }
    }

    /// Accessibility trust is required to observe keys in other apps and to paste into them.
    static func ensureTrusted(prompt: Bool) -> Bool {
        let options = [kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: prompt] as CFDictionary
        return AXIsProcessTrustedWithOptions(options)
    }
}
