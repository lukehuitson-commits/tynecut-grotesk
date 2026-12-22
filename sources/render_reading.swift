// Render the README specimen on macOS with "swift sources/render_reading.swift".
// Optional arguments: upright TTF, output PNG, layout (arches, alphabet or phrase).
// The companion italic TTF sits alongside the upright in fonts/ttf.
// The PNG uses the same 1920 × 960 canvas and 81 px margins as the other plates.
// At the 800 CSS pixel reference width, set opsz in points before
// applying the export scale, so the 10 px drawing uses the small optical master.
import AppKit
import CoreText

let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
let path = "fonts/ttf/TynecutGrotesk[SHRP,opsz,wght].ttf"
let input = CommandLine.arguments.count > 1 ? URL(fileURLWithPath: CommandLine.arguments[1]) : root.appendingPathComponent(path)
let output = CommandLine.arguments.count > 2 ? URL(fileURLWithPath: CommandLine.arguments[2]) : root.appendingPathComponent("documentation/tynecut-reading.png")
struct Column {
    let size: Int
    let weight: Int
    let name: String
    let passage: String
}

let columns = [
    Column(size: 16, weight: 400, name: "Regular", passage: """
    A bus crosses the Tyne Bridge. High above the Quayside, its wheels strike a joint in the road. You hear a clatter, then a low rumble. Look up. Here the long green curve breaks into a pattern of straight lines. One steel plate overlaps the next. Rows of rivets catch the light. Walk a little further along the river and turn around. The pieces fit together again in a single green arch.
    """),
    Column(size: 10, weight: 300, name: "Light", passage: """
    A bell rings on the Gateshead side of the Tyne. Half a dozen people on the Quayside stop to watch. The last cyclist rides off the Millennium Bridge and the gates swing shut. At first, you can only tell the bridge is moving by watching the far bank. A thin strip of water appears beneath the path. As the deck rises, the tall white arch leans out over the river. For a moment the two curves frame a narrow slice of sky. A boat slips through the opening, leaving two ripples that spread towards the stone walls on either side of the river. The people on board turn to look back. Someone waves and a dozen hands go up in reply. A boy runs along the railings on the Newcastle bank. He keeps pace with the boat until it rounds the bend. By the time the water is still again, the bridge is almost level. The gates open and people begin to cross again.
    """)
]

let italicInput = input.deletingLastPathComponent().appendingPathComponent(
    input.lastPathComponent.replacingOccurrences(of: "TynecutGrotesk", with: "TynecutGrotesk-Italic"))
let italicFace = CGFont(CGDataProvider(url: italicInput as CFURL)!)!
let face = CGFont(CGDataProvider(url: input as CFURL)!)!
let width: CGFloat = 800, height: CGFloat = 400, scale: CGFloat = 2.4
let margin: CGFloat = 81 / scale
let rgb = CGColorSpace(name: CGColorSpace.sRGB)!
let ink = CGColor(colorSpace: rgb, components: [CGFloat(6)/255, CGFloat(59)/255, CGFloat(51)/255, 1])!
let paper = CGColor(colorSpace: rgb, components: [1, 1, 1, 1])!
let context = CGContext(data: nil, width: Int(width * scale), height: Int(height * scale),
                        bitsPerComponent: 8, bytesPerRow: 0, space: rgb,
                        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
context.scaleBy(x: scale, y: scale)
context.setShouldSmoothFonts(false)
context.setShouldSubpixelPositionFonts(true)
context.setShouldSubpixelQuantizeFonts(false)
context.setFillColor(paper)
context.fill(CGRect(x: 0, y: 0, width: width, height: height))

func axis(_ tag: String) -> NSNumber {
    NSNumber(value: tag.utf8.reduce(UInt32(0)) { ($0 << 8) | UInt32($1) })
}

func font(_ size: CGFloat, _ weight: Int, italic: Bool = false) -> CTFont {
    let pointSize = min(16, max(7.5, size * 0.75))
    let variation = [axis("wght"): NSNumber(value: weight),
                     axis("SHRP"): NSNumber(value: 100),
                     axis("opsz"): NSNumber(value: Double(pointSize))]
    let descriptor = CTFontDescriptorCreateWithAttributes([kCTFontVariationAttribute: variation] as CFDictionary)
    let selected = CTFontCreateWithGraphicsFont(italic ? italicFace : face, size, nil, descriptor)
    precondition(CTFontGetSymbolicTraits(selected).contains(.traitItalic) == italic)
    let axes = CTFontCopyVariation(selected) as? [NSNumber: NSNumber] ?? [:]
    precondition(axes[axis("wght")]?.intValue ?? 400 == weight)
    precondition(abs((axes[axis("opsz")]?.doubleValue ?? 16) - Double(pointSize)) < 0.01)
    return selected
}

func line(_ text: String, _ type: CTFont) -> CTLine {
    let attrs: [NSAttributedString.Key: Any] = [.font: type, .foregroundColor: ink]
    return CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attrs))
}

let gutter: CGFloat = 28
let measure = (width - 2 * margin - 2 * gutter) / 3
let heading = font(15, 520)
let label = font(11, 400)
let divider = ink.copy(alpha: 0.32)!
let labelBaseline: CGFloat = 48
let textTop: CGFloat = 78
let lastBaseline: CGFloat = 362

@discardableResult
func draw(_ text: String, _ type: CTFont, x: CGFloat, baseline: CGFloat) -> CGFloat {
    let run = line(text, type)
    let box = CTLineGetBoundsWithOptions(run, [.useGlyphPathBounds])
    precondition(box.width <= measure + 1 && x + box.width <= width - margin + 1)
    precondition(baseline - box.minY <= height - 23)
    context.textPosition = CGPoint(x: x - box.minX, y: height - baseline)
    CTLineDraw(run, context)
    return x + box.width
}

func caption(_ name: String, _ size: Int, _ x: CGFloat, _ y: CGFloat) {
    let end = draw(name, heading, x: x, baseline: y)
    draw("\(size)px", label, x: end + 6, baseline: y)
}

func display(_ rows: [String], name: String, weight: Int, italic: Bool = false,
             size: Int, labelY: CGFloat, top: CGFloat, bottom: CGFloat) {
    caption(name, size, margin, labelY)
    let type = font(CGFloat(size), weight, italic: italic)
    let bounds = rows.map { CTLineGetBoundsWithOptions(line($0, type), [.useGlyphPathBounds]) }
    let first = top + bounds[0].maxY
    let last = bottom + bounds[rows.count - 1].minY
    let step = (last - first) / CGFloat(max(1, rows.count - 1))
    for (i, text) in rows.enumerated() {
        let baseline = first + CGFloat(i) * step
        precondition(baseline - bounds[i].minY <= bottom + 0.1)
        draw(text, type, x: margin, baseline: baseline)
    }
}

let layout = CommandLine.arguments.count > 3 ? CommandLine.arguments[3] : "alphabet"
switch layout {
case "arches":
    display(["AH"], name: "Bold 700", weight: 700,
            size: 150, labelY: labelBaseline, top: textTop, bottom: 187)
    display(["AH"], name: "Bold Italic 700", weight: 700, italic: true,
            size: 150, labelY: 224, top: 253, bottom: lastBaseline)
case "alphabet":
    display(["ABCDEFGHI", "JKLMNOPQR", "STUVWXYZ"], name: "Bold 700", weight: 700,
            size: 36, labelY: labelBaseline, top: textTop, bottom: 187)
    display(["abcdefghi", "jklmnopqr", "stuvwxyz &"], name: "Regular Italic 400", weight: 400, italic: true,
            size: 36, labelY: 224, top: 253, bottom: lastBaseline)
case "phrase":
    display(["A walk", "on the", "High", "Level"], name: "SemiBold 600", weight: 600,
            size: 72, labelY: labelBaseline, top: textTop, bottom: lastBaseline)
default:
    fatalError("Choose arches, alphabet or phrase.")
}

for (i, column) in columns.enumerated() {
    let index = i + 1
    let x = margin + CGFloat(index) * (measure + gutter)
    let body = font(CGFloat(column.size), column.weight)
    let centre = ((x - gutter / 2) * scale).rounded()
    context.setFillColor(divider)
    context.fill(CGRect(x: (centre - 1) / scale, y: margin,
                        width: 2 / scale, height: height - 2 * margin))
    caption("\(column.name) \(column.weight)", column.size, x, labelBaseline)
    var lines: [String] = []
    var current = ""
    for word in column.passage.split(separator: " ") {
        let candidate = current.isEmpty ? String(word) : current + " " + word
        if CTLineGetTypographicBounds(line(candidate, body), nil, nil, nil) > measure {
            lines.append(current)
            current = String(word)
        } else {
            current = candidate
        }
    }
    lines.append(current)
    precondition(lines.count > 1)
    let first = textTop + CTFontGetCapHeight(body)
    let step = (lastBaseline - first) / CGFloat(lines.count - 1)
    print(column.name, lines.count, "lines at", column.size, "px, leading", step)
    for (i, text) in lines.enumerated() {
        draw(text, body, x: x, baseline: first + CGFloat(i) * step)
    }
}
let image = NSBitmapImageRep(cgImage: context.makeImage()!)
try image.representation(using: .png, properties: [:])!.write(to: output, options: .atomic)
