#!/usr/bin/env python3
"""Static contract checks for the generated PortMaster LED controller."""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
source_path = root / "source/funkin/util/PortMasterLed.hx"
if not source_path.is_file():
    raise SystemExit(f"Generated LED controller not found: {source_path}")
source = source_path.read_text()

def method(name: str, next_name: str) -> str:
    start_marker = f"public static function {name}("
    end_marker = f"public static function {next_name}("
    start = source.find(start_marker)
    if start < 0:
        raise SystemExit(f"Missing LED method: {name}")
    end = source.find(end_marker, start + len(start_marker))
    if end < 0:
        raise SystemExit(f"Could not delimit LED method: {name}")
    return source[start:end]

checks = [
    ("note pulses are suppressed in White Beat", "if (feedbackMode == 'whiteBeat') return;" in method("note", "miss")),
    ("miss pulses are suppressed in White Beat", "if (feedbackMode == 'whiteBeat') return;" in method("miss", "menuBeat")),
    ("menu BPM uses white in White Beat", "pulse(feedbackMode == 'whiteBeat' ? 'White' : 'Orange', beatPulseDuration(140));" in method("menuBeat", "previewBeat")),
    ("preview BPM uses white in White Beat", "pulse(feedbackMode == 'whiteBeat' ? 'White' : 'Orange', beatPulseDuration(140));" in method("previewBeat", "songBeat")),
    ("song BPM is white-only in White Beat", "if (feedbackMode == 'whiteBeat') pulse('White', beatPulseDuration(140));" in method("songBeat", "gameOverBeat")),
    ("Game Over BPM uses white in White Beat", "pulse(feedbackMode == 'whiteBeat' ? 'White' : 'Cyan', beatPulseDuration(140));" in method("gameOverBeat", "titleBeat")),
    ("title BPM uses white in White Beat", "if (feedbackMode == 'whiteBeat')" in method("titleBeat", "loadingBeat") and "pulse('White', beatPulseDuration(140));" in method("titleBeat", "loadingBeat")),
    ("confirm does not create a non-BPM White Beat flash", "if (feedbackMode == 'whiteBeat') return;" in method("confirm", "selection")),
    ("loading pulse timer is disabled in White Beat", "if (!isEnabled() || feedbackMode == 'whiteBeat') return;" in method("startLoadingPulse", "stopLoadingPulse")),
    ("sustain LED is suppressed in White Beat", "feedbackMode == 'whiteBeat' || activeHoldDirections.length == 0" in source),
    ("tap pulse is bounded to 150-240ms", "Math.min(240, Math.max(150, durationMs))" in method("note", "miss")),
    ("miss restores active sustain color", "pulse('Purple', duration, resetMode);" in method("miss", "menuBeat")),
    ("bounded queue exists", "static var pending:Array<PortMasterLedRequest> = [];" in source and "pending.length >= 12" in source),
    ("OFF supersedes queued colors", "if (request.mode == 'OFF')" in source and "pending.splice(0, pending.length);" in source),
    ("safe Null backend exists", "class NullPortMasterLedBackend" in source),
]
for label, ok in checks:
    print(("PASS" if ok else "FAIL") + ": " + label)
failed = [label for label, ok in checks if not ok]
if failed:
    raise SystemExit(f"{len(failed)} LED contract check(s) failed: " + "; ".join(failed))
print(f"Verified {len(checks)} PortMaster LED behavior contracts.")
