import AVFoundation
import AppKit
import CoreImage

// compose SCRIPT.json SHOTSDIR AUDIODIR OUT.mp4
// Shows each line's screenshot for as long as its narration runs (plus a beat),
// with the narration under it.
let a = CommandLine.arguments
struct Line: Decodable { let id: String }
let lines = try JSONDecoder().decode([Line].self, from: Data(contentsOf: URL(fileURLWithPath: a[1])))
let shots = a[2], audio = a[3], out = URL(fileURLWithPath: a[4])
let W = 1920, H = 1174, fps: Int32 = 30
let lead = 0.6, tail = 0.9  // silence before and after each line

// 1. Timing.
var segs: [(id: String, start: Double, dur: Double, audio: AVURLAsset)] = []
var t = 0.0
for l in lines {
  let asset = AVURLAsset(url: URL(fileURLWithPath: "\(audio)/\(l.id).caf"))
  let d = try await asset.load(.duration).seconds
  segs.append((l.id, t, lead + d + tail, asset))
  t += lead + d + tail
}

// 2. Video of the stills.
let silent = out.deletingLastPathComponent().appendingPathComponent("stills.mp4")
try? FileManager.default.removeItem(at: silent)
let writer = try AVAssetWriter(outputURL: silent, fileType: .mp4)
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H, AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 8_000_000]])
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
writer.add(input)
writer.startWriting()
writer.startSession(atSourceTime: .zero)
let ctx = CIContext()
func frame(_ path: String) -> CVPixelBuffer {
  var pb: CVPixelBuffer?
  CVPixelBufferCreate(nil, W, H, kCVPixelFormatType_32ARGB, nil, &pb)
  var img = CIImage(contentsOf: URL(fileURLWithPath: path))!
  let s = min(Double(W) / img.extent.width, Double(H) / img.extent.height)
  img = img.transformed(by: CGAffineTransform(scaleX: s, y: s))
  let bg = CIImage(color: CIColor(red: 0.06, green: 0.07, blue: 0.08)).cropped(to: CGRect(x: 0, y: 0, width: W, height: H))
  img = img.transformed(by: CGAffineTransform(translationX: (Double(W) - img.extent.width) / 2, y: (Double(H) - img.extent.height) / 2)).composited(over: bg)
  ctx.render(img, to: pb!)
  return pb!
}
func append(_ pb: CVPixelBuffer, _ at: Double) {
  while !input.isReadyForMoreMediaData { usleep(2000) }
  adaptor.append(pb, withPresentationTime: CMTime(seconds: at, preferredTimescale: 600))
}
for s in segs {
  let pb = frame("\(shots)/\(s.id).png")
  // A frame every half second keeps players happy when seeking.
  var f = s.start
  while f < s.start + s.dur - 0.01 {
    append(pb, f)
    f += 0.5
  }
}
append(frame("\(shots)/\(segs.last!.id).png"), t)
input.markAsFinished()
await writer.finishWriting()

// 3. Add the narration.
let comp = AVMutableComposition()
let stills = AVURLAsset(url: silent)
let vsrc = try await stills.loadTracks(withMediaType: .video)[0]
let vt = comp.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!
try vt.insertTimeRange(CMTimeRange(start: .zero, duration: CMTime(seconds: t, preferredTimescale: 600)), of: vsrc, at: .zero)
let at = comp.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)!
for s in segs {
  let src = try await s.audio.loadTracks(withMediaType: .audio)[0]
  let d = try await s.audio.load(.duration)
  try at.insertTimeRange(CMTimeRange(start: .zero, duration: d), of: src, at: CMTime(seconds: s.start + lead, preferredTimescale: 600))
}
try? FileManager.default.removeItem(at: out)
let ex = AVAssetExportSession(asset: comp, presetName: AVAssetExportPresetHighestQuality)!
try await ex.export(to: out, as: .mp4)
print("wrote", out.path, String(format: "%.1f s", t))
