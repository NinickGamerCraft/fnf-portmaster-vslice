#!/usr/bin/env python3
"""Static contract checks for the generated PortMaster LED controller."""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
source_path = root / "source/funkin/util/PortMasterLed.hx"
if not source_path.is_file():
    raise SystemExit(f"Generated LED controller not found: {source_path}")
source = source_path.read_text()
play_state_path = root / "source/funkin/play/PlayState.hx"
if not play_state_path.is_file():
    raise SystemExit(f"Generated PlayState not found: {play_state_path}")
play_state = play_state_path.read_text()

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

title = method("titleBeat", "loadingBeat")
checks = [
    ("note pulses are suppressed in White Beat", "if (feedbackMode == 'whiteBeat') return;" in method("note", "miss")),
    ("miss pulses are suppressed in White Beat", "if (feedbackMode == 'whiteBeat') return;" in method("miss", "menuBeat")),
    ("menu BPM always uses solid Orange", "pulse('Orange', beatPulseDuration(140));" in method("menuBeat", "previewBeat")),
    ("Freeplay preview BPM is white in White Beat", "pulse(feedbackMode == 'whiteBeat' ? 'White' : 'Orange', beatPulseDuration(140));" in method("previewBeat", "songBeat")),
    ("song BPM is white-only in White Beat", "if (feedbackMode == 'whiteBeat') pulse('White', beatPulseDuration(140));" in method("songBeat", "gameOverBeat")),
    ("Game Over BPM always uses solid Cyan", "pulse('Cyan', beatPulseDuration(140));" in method("gameOverBeat", "titleBeat")),
    ("title always cycles Purple, Blue, White in every mode", "var colors:Array<String> = ['Purple', 'Blue', 'White'];" in title and "feedbackMode" not in title),
    ("title pulses use a beat-bounded duration", "pulse(color, beatPulseDuration(160));" in title),
    ("confirm always creates a white flash", "pulse('White', 180);" in method("confirm", "selection") and "feedbackMode" not in method("confirm", "selection")),
    ("loading pulse remains available in White Beat", "if (!isEnabled()) return;" in method("startLoadingPulse", "stopLoadingPulse") and "feedbackMode" not in method("startLoadingPulse", "stopLoadingPulse")),
    ("loading BPM pulse is white", "pulse('White', beatPulseDuration(140));" in method("loadingBeat", "startLoadingPulse")),
    ("sustain LED is suppressed in White Beat", "feedbackMode == 'whiteBeat' || activeHoldDirections.length == 0" in source),
    ("tap pulse is bounded to 150-240ms", "Math.min(240, Math.max(150, durationMs))" in method("note", "miss")),
    ("miss flashes Purple and restores active sustain color", "pulse('Purple', duration, resetMode);" in method("miss", "menuBeat")),
    ("wrong-direction ghost presses call miss feedback", "PortMasterLed.miss();" in play_state),
    ("cursor movement remains silent", "Cursor movement is intentionally silent" in method("selection", "idle")),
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
