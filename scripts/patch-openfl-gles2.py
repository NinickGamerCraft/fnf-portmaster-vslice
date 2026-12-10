#!/usr/bin/env python3
"""Select GLSL ES 1.00 for the PortMaster build in the pinned OpenFL checkout.

This is a build-tree-only patch. The upstream OpenFL source and desktop defaults
remain unchanged in the repository; PORTMASTER_GLES2 is supplied only by the
PortMaster Linux build command.
"""
from pathlib import Path
import sys

openfl = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
macro = openfl / "src" / "openfl" / "utils" / "_internal" / "ShaderMacro.hx"

if not macro.is_file():
    raise SystemExit(f"Pinned OpenFL ShaderMacro.hx not found: {macro}")

source = macro.read_text()
original = 'return #if (android) "100" #elseif (web) "100" #elseif (mac) "120" #elseif (desktop) "150" #else "100" #end;'
patched = 'return #if (PORTMASTER_GLES2) "100" #elseif (android) "100" #elseif (web) "100" #elseif (mac) "120" #elseif (desktop) "150" #else "100" #end;'

if patched in source:
    print("OpenFL already selects GLSL ES 1.00 for PORTMASTER_GLES2.")
elif source.count(original) == 1:
    macro.write_text(source.replace(original, patched, 1))
    print("Patched OpenFL default GLSL selection for PORTMASTER_GLES2.")
else:
    raise SystemExit(
        "Unexpected pinned OpenFL ShaderMacro.hx contents; refusing an "
        "unverified patch. Expected exactly one upstream default-version "
        "selection."
    )

result = macro.read_text()
if result.count(patched) != 1:
    raise SystemExit("OpenFL GLSL patch verification failed.")
if '#elseif (desktop) "150"' not in result:
    raise SystemExit("Desktop GLSL 150 default was unexpectedly changed.")

print(f"Validated OpenFL GLSL macro: {macro}")
