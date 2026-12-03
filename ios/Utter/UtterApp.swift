import SwiftUI

@main
struct UtterApp: App {
    @StateObject private var model = DictationModel()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(model)
                .preferredColorScheme(.dark)
                .task { await model.loadModel() }
                .onOpenURL { model.handle(url: $0) }
        }
    }
}
