// Render the README specimen on macOS with "swift sources/render_reading.swift".
// The PNG uses the same 1920 × 960 canvas and 81 px margins as the other plates.
// Its intended width in the README is 800 CSS pixels. Set opsz in points before
// applying the export scale, so the 10 px drawing uses the small optical master.
import AppKit
import CoreText

let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
let path = "fonts/ttf/TynecutGrotesk[SHRP,opsz,wght].ttf"
let input = CommandLine.arguments.count > 1 ? URL(fileURLWithPath: CommandLine.arguments[1]) : root.appendingPathComponent(path)
let output = CommandLine.arguments.count > 2 ? URL(fileURLWithPath: CommandLine.arguments[2]) : root.appendingPathComponent("documentation/tynecut-reading.png")
let passage = """
Stand beneath the Tyne Bridge and look up. The curve you see from the river breaks into a pattern of straight lines. One steel plate overlaps the next. Rows of rivets catch the light. The traffic overhead settles into a low rumble, broken now and then by the clatter of a bus crossing a joint in the road. Walk a little further along the Quayside and turn around. At this distance the rivets disappear and a single green arch spans the water between Newcastle and Gateshead.
"""
let face = CGFont(CGDataProvider(url: input as CFURL)!)!
let width: CGFloat = 800, height: CGFloat = 400, scale: CGFloat = 2.4
let margin: CGFloat = 81 / scale
let rgb = CGColorSpace(name: CGColorSpace.sRGB)!
let ink = CGColor(colorSpace: rgb, components: [CGFloat(6)/255, CGFloat(59)/255, CGFloat(51)/255, 1])!
let paper = CGColor(colorSpace: rgb, components: [1, CGFloat(207)/255, 0, 1])!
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

func font(_ size: CGFloat, _ weight: Int) -> CTFont {
    let pointSize = min(16, max(7.5, size * 0.75))
    let variation = [axis("wght"): NSNumber(value: weight),
                     axis("SHRP"): NSNumber(value: 100),
                     axis("opsz"): NSNumber(value: Double(pointSize))]
    let descriptor = CTFontDescriptorCreateWithAttributes([kCTFontVariationAttribute: variation] as CFDictionary)
    let selected = CTFontCreateWithGraphicsFont(face, size, nil, descriptor)
    let axes = CTFontCopyVariation(selected) as? [NSNumber: NSNumber] ?? [:]
    precondition(axes[axis("wght")]?.intValue ?? 400 == weight)
    precondition(abs((axes[axis("opsz")]?.doubleValue ?? 16) - Double(pointSize)) < 0.01)
    return selected
}

func line(_ text: String, _ type: CTFont) -> CTLine {
    let attrs: [NSAttributedString.Key: Any] = [.font: type, .foregroundColor: ink]
    return CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attrs))
}

func draw(_ text: String, _ type: CTFont, at baseline: CGFloat, right: Bool = false) {
    let run = line(text, type)
    let box = CTLineGetBoundsWithOptions(run, [.useGlyphPathBounds])
    precondition(box.width <= width - 2 * margin + 1)
    precondition(baseline - box.minY <= height - 20)
    context.textPosition = CGPoint(x: right ? width - margin - box.maxX : margin - box.minX,
                                   y: height - baseline)
    CTLineDraw(run, context)
}

func sample(_ size: Int, _ weight: Int, _ name: String, at top: CGFloat, leading: CGFloat) {
    let body = font(CGFloat(size), weight)
    draw("\(size)px", font(22, 550), at: top)
    draw("\(name) \(weight)", font(22, 450), at: top, right: true)
    var lines: [String] = []
    var current = ""
    for word in passage.split(separator: " ") {
        let candidate = current.isEmpty ? String(word) : current + " " + word
        if CTLineGetTypographicBounds(line(candidate, body), nil, nil, nil) > width - 2 * margin {
            lines.append(current)
            current = String(word)
        } else {
            current = candidate
        }
    }
    lines.append(current)
    for (i, text) in lines.enumerated() {
        draw(text, body, at: top + 19 + CGFloat(size) + CGFloat(i) * leading)
    }
}

sample(10, 300, "Light", at: 51, leading: 17)
context.setFillColor(ink)
context.fill(CGRect(x: margin, y: height - 158, width: width - 2 * margin, height: 4 / scale))
sample(16, 400, "Regular", at: 208, leading: 27)
let image = NSBitmapImageRep(cgImage: context.makeImage()!)
try image.representation(using: .png, properties: [:])!.write(to: output, options: .atomic)
