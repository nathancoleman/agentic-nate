import AVFoundation
import Foundation

// record OUT.wav SECONDS: counts down, then records the default microphone
// as 24 kHz mono 16-bit WAV for SECONDS.
let args = CommandLine.arguments
let out = URL(fileURLWithPath: args.count > 1 ? args[1] : "voice.wav")
let secs = args.count > 2 ? Double(args[2]) ?? 25 : 25

let sem = DispatchSemaphore(value: 0)
AVCaptureDevice.requestAccess(for: .audio) { ok in
  if !ok { print("Microphone access was denied."); exit(1) }
  sem.signal()
}
sem.wait()

let settings: [String: Any] = [
  AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 24000, AVNumberOfChannelsKey: 1,
  AVLinearPCMBitDepthKey: 16, AVLinearPCMIsFloatKey: false, AVLinearPCMIsBigEndianKey: false,
]
let rec = try AVAudioRecorder(url: out, settings: settings)
for n in [3, 2, 1] {
  print("Recording in \(n)…")
  sleep(1)
}
print("Recording now: read the passage at a natural pace (\(Int(secs)) s).")
rec.record(forDuration: secs)
Thread.sleep(forTimeInterval: secs + 0.3)
rec.stop()
print("Saved \(out.path)")
