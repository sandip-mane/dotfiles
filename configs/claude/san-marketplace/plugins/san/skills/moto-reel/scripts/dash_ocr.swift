import Foundation
import Vision
import AppKit
let dir = CommandLine.arguments[1]
let files = try! FileManager.default.contentsOfDirectory(atPath: dir).filter{$0.hasSuffix(".jpg")}.sorted()
let lock = NSLock(); var out = [String](repeating: "", count: files.count)
DispatchQueue.concurrentPerform(iterations: files.count) { i in
  autoreleasepool {
    guard let img = NSImage(contentsOfFile: dir + "/" + files[i]), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { return }
    let r = VNRecognizeTextRequest(); r.recognitionLevel = .accurate; r.usesLanguageCorrection = false
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([r])
    let s = (r.results ?? []).compactMap { o -> String? in
      guard let t = o.topCandidates(1).first else { return nil }
      let b = o.boundingBox
      return String(format: "%@@%.2f,%.2f", t.string, b.midX, 1 - b.midY)
    }.joined(separator: "|")
    lock.lock(); out[i] = files[i] + "\t" + s; lock.unlock()
  }
}
print(out.joined(separator: "\n"))
