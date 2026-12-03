import SwiftUI

@main
struct UtterMacApp: App {
    @StateObject private var dictation = MacDictation()

    var body: some Scene {
        MenuBarExtra {
            MenuContent().environmentObject(dictation)
        } label: {
            Image(systemName: dictation.menuBarSymbol)
                .task { await dictation.boot() }
        }
        .menuBarExtraStyle(.window)

        Settings {
            MacSettingsView().environmentObject(dictation)
        }
    }
}

struct MenuContent: View {
    @EnvironmentObject var d: MacDictation

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("Utter").font(.title2.bold())
                Spacer()
                Circle().fill(color).frame(width: 9, height: 9)
                Text(status).font(.system(.caption, design: .monospaced)).foregroundStyle(.secondary)
            }

            if !d.trusted {
                VStack(alignment: .leading, spacing: 6) {
                    Text("Allow Accessibility so Utter can hear your hotkey and type for you.")
                        .font(.callout)
                    Button("Open Accessibility settings") {
                        d.requestAccessibility()
                        NSWorkspace.shared.open(URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")!)
                    }
                }
                .padding(10)
                .background(Color.orange.opacity(0.15), in: RoundedRectangle(cornerRadius: 8))
            }

            Text("Hold **\(d.hotkey.label)**, speak, release.").font(.callout)

            Picker("Cleanup", selection: $d.mode) {
                Text("Local · free").tag("local")
                Text("Claude polish").tag("claude")
            }
            .pickerStyle(.segmented)

            if !d.lastText.isEmpty {
                VStack(alignment: .leading, spacing: 4) {
                    Text("Last dictation").font(.caption).foregroundStyle(.secondary)
                    Text(d.lastText).lineLimit(4).textSelection(.enabled)
                }
            }
            if let note = d.note {
                Text(note).font(.caption).foregroundStyle(.orange)
            }

            Divider()
            HStack {
                SettingsLink { Text("Settings…") }
                Spacer()
                Button("Quit Utter") { NSApplication.shared.terminate(nil) }
            }
        }
        .padding(16)
        .frame(width: 320)
    }

    private var status: String {
        switch d.phase {
        case .loading: "loading model"
        case .ready: "ready"
        case .recording: "listening"
        case .working: "working"
        case .failed: "error"
        }
    }

    private var color: Color {
        switch d.phase {
        case .ready: .cyan
        case .recording: .pink
        case .working: .yellow
        case .failed: .red
        case .loading: .gray
        }
    }
}

struct MacSettingsView: View {
    @EnvironmentObject var d: MacDictation
    @State private var apiKey = Keychain.read()

    var body: some View {
        Form {
            Section("Dictation") {
                Picker("Hold to talk", selection: $d.hotkey) {
                    ForEach(HotkeyMonitor.Key.allCases) { Text($0.label).tag($0) }
                }
                Toggle("Sounds", isOn: $d.sounds)
                TextField("Whisper model", text: $d.whisperModel, prompt: Text("Recommended for this Mac"))
            }
            Section("Claude polish") {
                SecureField("API key", text: $apiKey, prompt: Text("sk-ant-…"))
                    .onSubmit { Keychain.save(apiKey.trimmingCharacters(in: .whitespacesAndNewlines)) }
                TextField("Model", text: $d.claudeModel)
                Text("Stored in your Keychain. Only used in Claude mode. claude-haiku-5-5 is faster and cheaper.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            if case .failed(let msg) = d.phase {
                Section("Problem") { Text(msg).foregroundStyle(.red) }
            }
        }
        .formStyle(.grouped)
        .frame(width: 460)
        .onDisappear { Keychain.save(apiKey.trimmingCharacters(in: .whitespacesAndNewlines)) }
    }
}
