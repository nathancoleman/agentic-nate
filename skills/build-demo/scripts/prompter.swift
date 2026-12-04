import AppKit
import Carbon.HIToolbox

// prompter SCRIPT.json: a teleprompter that hangs from the MacBook's notch: the current step's
// action (small) and line (large). ⌃⌥→ next, ⌃⌥← back, ⌃⌥Q quit. The window is
// marked hidden from screen capture.
struct Step: Decodable {
  let action: String?
  let say: String
}

let path = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "prompter.json"
let steps = try! JSONDecoder().decode([Step].self, from: Data(contentsOf: URL(fileURLWithPath: path)))
var index = 0

let app = NSApplication.shared
app.setActivationPolicy(.accessory)

let screen = NSScreen.screens.first { $0.safeAreaInsets.top > 0 } ?? NSScreen.main!
let width: CGFloat = 760, height: CGFloat = 190
let frame = NSRect(x: screen.frame.midX - width / 2, y: screen.frame.maxY - height, width: width, height: height)
let window = NSPanel(contentRect: frame, styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
window.level = .screenSaver
window.backgroundColor = .clear
window.isOpaque = false
window.hasShadow = false
window.sharingType = ProcessInfo.processInfo.environment["PROMPTER_CAPTURABLE"] == nil ? .none : .readOnly
window.ignoresMouseEvents = true
window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary]

let box = NSView(frame: NSRect(origin: .zero, size: frame.size))
box.wantsLayer = true
box.layer?.backgroundColor = NSColor.black.cgColor
box.layer?.cornerRadius = 22
box.layer?.maskedCorners = [.layerMinXMinYCorner, .layerMaxXMinYCorner]
window.contentView = box

// Leave room for the notch itself at the top.
let notch = max(screen.safeAreaInsets.top, 32)
func label(_ size: CGFloat, _ color: NSColor) -> NSTextField {
  let l = NSTextField(wrappingLabelWithString: "")
  l.font = .systemFont(ofSize: size, weight: size > 16 ? .medium : .regular)
  l.textColor = color
  l.alignment = .center
  l.maximumNumberOfLines = 0
  box.addSubview(l)
  return l
}
let action = label(12, NSColor(white: 0.6, alpha: 1))
let say = label(17, .white)

func show() {
  let s = steps[index]
  action.stringValue = "\(index + 1)/\(steps.count) · \(s.action ?? "")"
  say.stringValue = s.say
  let inner = width - 48
  action.frame = NSRect(x: 24, y: height - notch - 22, width: inner, height: 18)
  say.frame = NSRect(x: 24, y: 10, width: inner, height: height - notch - 34)
}

// Global hotkeys, no accessibility permission needed.
var handler: EventHandlerRef?
var spec = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
InstallEventHandler(GetApplicationEventTarget(), { _, event, _ in
  var id = EventHotKeyID()
  GetEventParameter(event, EventParamName(kEventParamDirectObject), EventParamType(typeEventHotKeyID), nil, MemoryLayout<EventHotKeyID>.size, nil, &id)
  switch id.id {
  case 1: index = min(index + 1, steps.count - 1)
  case 2: index = max(index - 1, 0)
  default: NSApp.terminate(nil)
  }
  show()
  return noErr
}, 1, &spec, nil, &handler)
var refs: [EventHotKeyRef?] = []
for (n, key) in [(1, kVK_RightArrow), (2, kVK_LeftArrow), (3, kVK_ANSI_Q)] {
  var ref: EventHotKeyRef?
  RegisterEventHotKey(UInt32(key), UInt32(controlKey | optionKey), EventHotKeyID(signature: OSType(0x5150_5452), id: UInt32(n)), GetApplicationEventTarget(), 0, &ref)
  refs.append(ref)
}

show()
window.orderFrontRegardless()
app.run()
