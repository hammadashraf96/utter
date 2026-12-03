import Foundation

/// Free, offline cleanup rules, a port of utter/cleanup.py (keep the two in sync).
enum Cleanup {
    private static func re(_ pattern: String) -> NSRegularExpression {
        // patterns are constants; a bad one is a programming error
        try! NSRegularExpression(pattern: pattern, options: [.caseInsensitive])
    }

    private static let fillers = re(#"(?<![\w'])(?:u+m+|u+h+|e+r+m+|e+r+|a+h+|h+m+|m+h*m+)(?![\w'])[,.]?\s*"#)
    private static let repeats = re(#"\b(\w+)(?:[,]?\s+\1\b)+"#)
    private static let scratch = re(#"(?:^|(?<=[.!?\n]))[^.!?\n]*?\bscratch that\b[.,!?]?\s*"#)
    private static let newParagraph = re(#"[,.]?\s*\bnew paragraph\b[,.]?\s*"#)
    private static let newLine = re(#"[,.]?\s*\bnew line\b[,.]?\s*"#)

    private static func sub(_ regex: NSRegularExpression, _ s: String, _ template: String) -> String {
        regex.stringByReplacingMatches(in: s, range: NSRange(s.startIndex..., in: s), withTemplate: template)
    }

    private static func sub(_ pattern: String, _ s: String, _ template: String, caseInsensitive: Bool = false) -> String {
        let r = try! NSRegularExpression(pattern: pattern, options: caseInsensitive ? [.caseInsensitive] : [])
        return sub(r, s, template)
    }

    static func clean(_ text: String, replace: [String: String] = [:]) -> String {
        var t = text.split(whereSeparator: \.isWhitespace).joined(separator: " ")
        if t.isEmpty { return "" }
        t = sub(scratch, t, " ")
        t = sub(fillers, t, "")
        t = sub(repeats, t, "$1")
        t = sub(newParagraph, t, "\n\n")
        t = sub(newLine, t, "\n")
        for (wrong, right) in replace {
            let escaped = NSRegularExpression.escapedPattern(for: wrong)
            t = sub(#"(?<!\w)"# + escaped + #"(?!\w)"#, t, NSRegularExpression.escapedTemplate(for: right), caseInsensitive: true)
        }
        t = sub(#"\s+([,.!?;:])"#, t, "$1")
        t = sub(#"([,;:])(?=[^\s\d])"#, t, "$1 ")
        t = sub(#",{2,}|,(?=[.!?])"#, t, "")
        t = sub(#"^[,.\s]+"#, t, "")
        t = sub(#"[ \t]{2,}"#, t, " ")
        t = sub(#" *\n *"#, t, "\n").trimmingCharacters(in: .whitespacesAndNewlines)
        if t.isEmpty { return "" }
        t = capitalizeSentences(t)
        if t.split(separator: " ").count >= 3, let last = t.last, !".!?\n:;)\"'".contains(last) {
            t += "."
        }
        return t
    }

    private static func capitalizeSentences(_ s: String) -> String {
        var out = ""
        var capitalizeNext = true
        for ch in s {
            if capitalizeNext, ch.isLetter {
                out += ch.uppercased()
                capitalizeNext = false
            } else {
                out.append(ch)
                if ".!?\n".contains(ch) { capitalizeNext = true }
                else if !ch.isWhitespace { capitalizeNext = false }
            }
        }
        return sub(#"\bi\b"#, out, "I")
    }
}
