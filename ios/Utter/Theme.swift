import SwiftUI

/// Same oscilloscope palette as the portfolio and the desktop app.
enum Theme {
    static let bg = Color(red: 0.027, green: 0.035, blue: 0.047)        // #07090c
    static let panel = Color(red: 0.059, green: 0.078, blue: 0.106)     // #0f141b
    static let line = Color(red: 0.114, green: 0.149, blue: 0.196)      // #1d2632
    static let text = Color(red: 0.91, green: 0.93, blue: 0.953)        // #e8edf3
    static let muted = Color(red: 0.576, green: 0.631, blue: 0.702)     // #93a1b3
    static let cyan = Color(red: 0.133, green: 0.827, blue: 0.933)      // #22d3ee
    static let pink = Color(red: 0.957, green: 0.447, blue: 0.714)      // #f472b6
    static let yellow = Color(red: 0.961, green: 0.851, blue: 0.039)    // #f5d90a
    static let green = Color(red: 0.29, green: 0.871, blue: 0.502)      // #4ade80
}

/// Faint graticule background.
struct Graticule: View {
    var body: some View {
        Canvas { ctx, size in
            var p = Path()
            stride(from: 0, through: size.width, by: 32).forEach { p.move(to: CGPoint(x: $0, y: 0)); p.addLine(to: CGPoint(x: $0, y: size.height)) }
            stride(from: 0, through: size.height, by: 32).forEach { p.move(to: CGPoint(x: 0, y: $0)); p.addLine(to: CGPoint(x: size.width, y: $0)) }
            ctx.stroke(p, with: .color(.white.opacity(0.04)), lineWidth: 1)
        }
        .ignoresSafeArea()
    }
}

/// Live trace whose amplitude follows the microphone level.
struct ScopeTrace: View {
    var level: Float
    var color: Color
    var body: some View {
        TimelineView(.animation) { timeline in
            Canvas { ctx, size in
                let t = timeline.date.timeIntervalSinceReferenceDate
                let amp = size.height * 0.08 + size.height * 0.38 * CGFloat(level)
                var p = Path()
                for x in stride(from: 0, through: size.width, by: 2) {
                    let phase = Double(x / size.width) * .pi * 6 - t * 4
                    let y = size.height / 2 - amp * CGFloat(sin(phase)) * CGFloat(0.6 + 0.4 * sin(phase * 0.37))
                    x == 0 ? p.move(to: CGPoint(x: x, y: y)) : p.addLine(to: CGPoint(x: x, y: y))
                }
                ctx.stroke(p, with: .color(color.opacity(0.25)), lineWidth: 8)
                ctx.stroke(p, with: .color(color), lineWidth: 2)
            }
        }
    }
}
