#!/usr/bin/env python3
"""Apply only low-risk PortMaster runtime defaults to pinned FNF 0.8.6.

This deliberately preserves upstream asset preloading and LoadingState behavior.
The only changes disable verbose console/file tracing, which upstream documents
as a substantial performance cost. No gameplay, timing, input, or rendering
behavior is modified.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
project = root / "project.hxp"

if not project.is_file():
    raise SystemExit(f"Pinned FNF project.hxp not found: {project}")

source = project.read_text()

patches = (
    (
        "    FEATURE_LOG_TRACE.apply(this, true);",
        "    FEATURE_LOG_TRACE.apply(this, false); // PortMaster: avoid trace overhead.",
    ),
    (
        "    FEATURE_DEBUG_FILE_LOGGING.apply(this, FEATURE_DEBUG_FUNCTIONS.isEnabled(this));",
        "    FEATURE_DEBUG_FILE_LOGGING.apply(this, false); // PortMaster: avoid file I/O overhead.",
    ),
)

for original, replacement in patches:
    if replacement in source:
        continue
    count = source.count(original)
    if count != 1:
        raise SystemExit(
            f"Unexpected pinned project.hxp: expected one occurrence of {original!r}, found {count}"
        )
    source = source.replace(original, replacement, 1)

for _, replacement in patches:
    if source.count(replacement) != 1:
        raise SystemExit(f"PortMaster runtime patch verification failed: {replacement}")

if "FEATURE_LOG_TRACE.apply(this, true);" in source:
    raise SystemExit("Verbose trace logging remains enabled.")
if "FEATURE_DEBUG_FILE_LOGGING.apply(this, FEATURE_DEBUG_FUNCTIONS.isEnabled(this));" in source:
    raise SystemExit("Debug file logging policy was not replaced.")

project.write_text(source)
print("PortMaster low-overhead defaults applied: trace and debug file logging disabled.")
print("Upstream asset preloading, LoadingState, timing, and input code left unchanged.")
