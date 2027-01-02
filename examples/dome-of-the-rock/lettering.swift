// Sets the two bands of writing as real, joined Arabic and saves them as assets/lettering.png (white on black), which tiles.py
// lays on the building. Needs macOS (Diwan Thuluth comes with it):  swift lettering.swift
// Input: assets/verses.json, the Quran text. Rows 0-7: the eight sides. Rows 8-11: the four quarters of the drum.
// The text runs right to left, so each next row is the next stretch to the viewer's left. Words are never cut between rows.
import AppKit

let W = 4096.0
let bands: [(key: String, rows: Int, px: Double, metres: Double, high: Double)] =
    [("octagon", 8, 160, 20.59, 0.81), ("drum", 4, 280, 17.67, 1.21)]
let verses = try! JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: "assets/verses.json"))) as! [String: Any]
let font = CTFontCreateWithName("DiwanThuluth" as CFString, 100, nil)
precondition(CTFontCopyPostScriptName(font) as String == "DiwanThuluth", "Diwan Thuluth is not installed")
let H = bands.reduce(0) { $0 + Double($1.rows) * $1.px }
let ctx = CGContext(data: nil, width: Int(W), height: Int(H), bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: 0)!
ctx.setFillColor(gray: 0, alpha: 1); ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))

func line(_ words: ArraySlice<String>) -> CTLine {
    let l = CTLineCreateWithAttributedString(NSAttributedString(string: words.joined(separator: " "), attributes: [.font: font, .foregroundColor: NSColor.white]))
    for r in CTLineGetGlyphRuns(l) as! [CTRun] {
        let f = (CTRunGetAttributes(r) as NSDictionary)[kCTFontAttributeName as String] as! CTFont
        precondition(CTFontCopyPostScriptName(f) as String == "DiwanThuluth", "a letter is missing from the font in: \(words.joined(separator: " "))")
    }
    return l
}
func box(_ l: CTLine) -> CGRect { CTLineGetBoundsWithOptions(l, .useGlyphPathBounds) }

var top = H
for b in bands {
    let words = ((verses[b.key] as! [String: Any])["verses"] as! [String]).joined(separator: " ").split(separator: " ").map(String.init)
    let widths = words.map { Double(CTLineGetTypographicBounds(line([$0]), nil, nil, nil)) }
    // share the words out so that the longest row is as short as it can be
    var lo = widths.max()!, hi = widths.reduce(0, +) + 1, cuts: [Int] = []
    func split(_ most: Double) -> [Int] {
        var c = [0], w = 0.0
        for (i, x) in widths.enumerated() { if w + x > most { c.append(i); w = 0 }; w += x }
        return c + [words.count]
    }
    for _ in 0..<50 { let m = (lo + hi) / 2; if split(m).count - 1 <= b.rows { hi = m } else { lo = m } }
    cuts = split(hi)
    precondition(cuts.count - 1 == b.rows, "the words do not fill the rows")
    let rows = (0..<b.rows).map { line(words[cuts[$0]..<cuts[$0 + 1]]) }, boxes = rows.map(box)
    let low = boxes.map { Double($0.minY) }.min()!, high = boxes.map { Double($0.maxY) }.max()!
    let sy = b.px * 0.93 / (high - low)
    for (i, l) in rows.enumerated() {
        let sx = W * 0.985 / Double(boxes[i].width)
        // 1.00 means the letters keep their drawn shape on the building
        print(b.key, i, String(format: "stretch %.2f", (sx * b.metres / W) / (sy * b.high / b.px)), words[cuts[i]..<cuts[i + 1]].joined(separator: " "))
        ctx.saveGState()
        ctx.clip(to: CGRect(x: 0, y: top - b.px, width: W, height: b.px))
        ctx.translateBy(x: W * 0.0075 - Double(boxes[i].minX) * sx, y: top - b.px * 0.965 - low * sy)
        ctx.scaleBy(x: sx, y: sy)
        ctx.textPosition = .zero
        CTLineDraw(l, ctx)
        ctx.restoreGState()
        top -= b.px
    }
}
try! NSBitmapImageRep(cgImage: ctx.makeImage()!).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "assets/lettering.png"))
