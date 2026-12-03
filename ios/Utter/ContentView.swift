import SwiftUI
import UIKit

struct ContentView: View {
    @EnvironmentObject var model: DictationModel
    @State private var showSettings = false

    var body: some View {
        ZStack {
            Theme.bg.ignoresSafeArea()
            Graticule()
            VStack(spacing: 22) {
                header
                Spacer(minLength: 8)
                ScopeTrace(level: model.level, color: traceColor)
                    .frame(height: 120)
                    .opacity(model.phase == .recording ? 1 : 0.35)
                statusLine
                micButton
                if model.phase == .recording {
                    Button("Cancel") { model.cancel() }
                        .font(.system(.subheadline, design: .monospaced)).foregroundStyle(Theme.muted)
                }
                Spacer(minLength: 8)
                resultCard
                modePicker
            }
            .padding(20)
        }
        .sheet(isPresented: $showSettings) { SettingsView().environmentObject(model) }
    }

    private var header: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text("Utter").font(.system(size: 34, weight: .bold)).foregroundStyle(Theme.text)
                Text("speak · it types").font(.system(.caption, design: .monospaced)).foregroundStyle(Theme.cyan)
            }
            Spacer()
            Button { showSettings = true } label: {
                Image(systemName: "gearshape").font(.title2).foregroundStyle(Theme.muted)
            }
            .accessibilityLabel("Settings")
        }
    }

    private var traceColor: Color {
        switch model.phase {
        case .recording: Theme.pink
        case .working: Theme.yellow
        default: Theme.cyan
        }
    }

    private var statusLine: some View {
        Text(statusText)
            .font(.system(.footnote, design: .monospaced))
            .foregroundStyle(Theme.muted)
            .multilineTextAlignment(.center)
            .frame(minHeight: 36)
    }

    private var statusText: String {
        switch model.phase {
        case .loading: "Loading speech model… (first launch downloads it)"
        case .ready: model.fromKeyboard ? "Tap to dictate for the keyboard" : "Tap to dictate"
        case .recording: "Listening… tap to finish"
        case .working: model.mode == "claude" ? "Transcribing and polishing…" : "Transcribing…"
        case .failed(let msg): msg
        }
    }

    private var micButton: some View {
        Button { Task { await model.toggle() } } label: {
            ZStack {
                Circle().fill(Theme.panel).frame(width: 150, height: 150)
                Circle().stroke(traceColor, lineWidth: 4).frame(width: 150, height: 150)
                    .shadow(color: traceColor.opacity(0.6), radius: model.phase == .recording ? 22 : 8)
                    .scaleEffect(model.phase == .recording ? 1 + CGFloat(model.level) * 0.12 : 1)
                    .animation(.easeOut(duration: 0.1), value: model.level)
                if model.phase == .working || model.phase == .loading {
                    ProgressView().tint(traceColor).scaleEffect(1.6)
                } else {
                    Image(systemName: model.phase == .recording ? "stop.fill" : "mic.fill")
                        .font(.system(size: 52, weight: .semibold)).foregroundStyle(traceColor)
                }
            }
        }
        .disabled(model.phase == .loading || model.phase == .working)
        .accessibilityLabel(model.phase == .recording ? "Stop dictation" : "Start dictation")
    }

    @ViewBuilder private var resultCard: some View {
        if !model.lastText.isEmpty || model.note != nil {
            VStack(alignment: .leading, spacing: 10) {
                if !model.lastText.isEmpty {
                    Text(model.lastText).foregroundStyle(Theme.text).textSelection(.enabled)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
                HStack {
                    if let note = model.note {
                        Text(note).font(.system(.caption, design: .monospaced)).foregroundStyle(Theme.green)
                    }
                    Spacer()
                    if !model.lastText.isEmpty {
                        Button { UIPasteboard.general.string = model.lastText } label: {
                            Label("Copy", systemImage: "doc.on.doc").font(.caption)
                        }.tint(Theme.cyan)
                    }
                }
            }
            .padding(16)
            .background(Theme.panel, in: RoundedRectangle(cornerRadius: 14))
            .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.line))
        }
    }

    private var modePicker: some View {
        Picker("Cleanup", selection: $model.mode) {
            Text("Local · free").tag("local")
            Text("Claude polish").tag("claude")
        }
        .pickerStyle(.segmented)
    }
}

struct SettingsView: View {
    @EnvironmentObject var model: DictationModel
    @Environment(\.dismiss) private var dismiss
    @State private var apiKey = Keychain.read()

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    Label("Settings > General > Keyboard > Keyboards > Add New Keyboard > Utter", systemImage: "1.circle")
                    Label("Tap Utter in that list and turn on Allow Full Access (lets the keyboard receive text from the app; nothing is sent anywhere).", systemImage: "2.circle")
                    Label("In any app, switch to the Utter keyboard (globe key) and tap the mic.", systemImage: "3.circle")
                } header: { Text("Set up the keyboard") }

                Section {
                    SecureField("sk-ant-…", text: $apiKey)
                        .textInputAutocapitalization(.never).autocorrectionDisabled()
                    TextField("Model", text: $model.claudeModel)
                        .textInputAutocapitalization(.never).autocorrectionDisabled()
                } header: { Text("Claude polish") } footer: {
                    Text("Stored in the iOS Keychain. Only used in Claude mode; your text is sent to Anthropic to be polished. claude-haiku-5-5 is faster and cheaper.")
                }

                Section {
                    TextField("Recommended for this iPhone", text: $model.whisperModel)
                        .textInputAutocapitalization(.never).autocorrectionDisabled()
                    Toggle("Keep history on this iPhone", isOn: $model.keepHistory)
                } header: { Text("Speech") } footer: {
                    Text("Leave the model empty for the recommended one, or enter a WhisperKit model name such as \"tiny\". Restart the app after changing it.")
                }

                if !model.history.isEmpty {
                    Section {
                        ForEach(model.history, id: \.self) { item in
                            Text(item).lineLimit(3).swipeActions {
                                Button("Copy") { UIPasteboard.general.string = item }.tint(Theme.cyan)
                            }
                        }
                        Button("Clear history", role: .destructive) { model.clearHistory() }
                    } header: { Text("History") }
                }
            }
            .navigationTitle("Settings")
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { Keychain.save(apiKey.trimmingCharacters(in: .whitespacesAndNewlines)); dismiss() }
                }
            }
        }
        .preferredColorScheme(.dark)
    }
}
