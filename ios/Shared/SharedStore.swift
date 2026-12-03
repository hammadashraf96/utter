import Foundation

/// Hand-off between the Utter app (which records) and the Utter keyboard (which types).
/// Both targets belong to the same App Group, so they share these UserDefaults.
enum SharedStore {
    static let appGroup = "group.com.hammadashraf96.utter"   // must match both .entitlements files
    static let resultNotification = "com.hammadashraf96.utter.result"

    private static var defaults: UserDefaults? { UserDefaults(suiteName: appGroup) }
    private static let pendingKey = "pendingText"
    private static let pendingDateKey = "pendingDate"

    /// Called by the app when a dictation started from the keyboard is ready.
    static func setPending(_ text: String) {
        defaults?.set(text, forKey: pendingKey)
        defaults?.set(Date(), forKey: pendingDateKey)
        postDarwinNotification(resultNotification)
    }

    /// Called by the keyboard: returns the waiting text once, then clears it.
    /// Results older than 10 minutes are discarded so stale text never appears.
    static func takePending() -> String? {
        guard let d = defaults, let text = d.string(forKey: pendingKey), !text.isEmpty else { return nil }
        let age = Date().timeIntervalSince(d.object(forKey: pendingDateKey) as? Date ?? .distantPast)
        d.removeObject(forKey: pendingKey)
        d.removeObject(forKey: pendingDateKey)
        return age < 600 ? text : nil
    }

    // MARK: Darwin notifications (work across processes, carry no data)

    static func postDarwinNotification(_ name: String) {
        CFNotificationCenterPostNotification(CFNotificationCenterGetDarwinNotifyCenter(),
                                             CFNotificationName(name as CFString), nil, nil, true)
    }

    /// Re-posts a Darwin notification as a regular NotificationCenter notification in this process.
    static func observeDarwinNotification(_ name: String) {
        CFNotificationCenterAddObserver(
            CFNotificationCenterGetDarwinNotifyCenter(), nil,
            { _, _, cfName, _, _ in
                guard let cfName else { return }
                NotificationCenter.default.post(name: Notification.Name(cfName.rawValue as String), object: nil)
            },
            name as CFString, nil, .deliverImmediately)
    }
}
