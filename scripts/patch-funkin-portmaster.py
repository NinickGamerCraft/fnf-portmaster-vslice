#!/usr/bin/env python3
"""Apply conservative, PortMaster-only build defaults to the pinned FNF 0.8.6 tree.

This patch disables high-volume trace logging, which upstream explicitly documents
as a performance cost. It does not remove shaders, change input timing, or alter
desktop/mobile builds outside this isolated CI checkout.
"""
from pathlib import Path
import sys

project = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve() / "project.hxp"
if not project.is_file():
    raise SystemExit(f"FNF project.hxp not found: {project}")

source = project.read_text()
old = "    FEATURE_LOG_TRACE.apply(this, true);"
new = "    FEATURE_LOG_TRACE.apply(this, false); // PortMaster: avoid per-frame/asset trace overhead."
if new in source:
    print("PortMaster trace logging is already disabled.")
elif source.count(old) == 1:
    project.write_text(source.replace(old, new, 1))
    print("Disabled FEATURE_LOG_TRACE for the PortMaster build.")
else:
    raise SystemExit("Unexpected project.hxp: could not uniquely locate FEATURE_LOG_TRACE default.")

result = project.read_text()
if result.count(new) != 1:
    raise SystemExit("PortMaster logging patch verification failed.")
if "FEATURE_DEBUG_FILE_LOGGING.apply(this, FEATURE_DEBUG_FUNCTIONS.isEnabled(this));" not in result:
    raise SystemExit("Unexpected debug-file-logging policy; refusing an unverified patch.")

print(f"Validated PortMaster build settings in {project}")
