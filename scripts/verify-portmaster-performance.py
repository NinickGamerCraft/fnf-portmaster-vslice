#!/usr/bin/env python3
"""Static checks for low-end GLES2 shader and startup diagnostics patches."""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
checks = []

def read(path: str) -> str:
    file = root / path
    if not file.is_file():
        raise SystemExit(f"Required patched source is missing: {file}")
    return file.read_text()

drop = read("source/funkin/graphics/shaders/DropShadowShader.hx")
start = drop.find("float lwidth_manual(")
end = drop.find("\n      }", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate patched DropShadowShader AA function")
aa = drop[start:end]
checks.append(("DropShadow AA avoids neighbor texture fetches", "return 0.035;" in aa and "getTexRGBA" not in aa))

rain = read("assets/preload/shaders/rain.frag")
checks.append(("rain shader uses three layers on Mali", "const int numLayers = 3;" in rain and "float scales[3];" in rain and "scales[3] =" not in rain))

project = read("project.hxp")
init_state = read("source/funkin/InitState.hx")
checks.append(("shared library is registered without preloading", 'addAssetLibrary("shared", false, false)' in project and 'addAssetPath("assets/shared", "assets/shared", "shared", ["*"], exclude, false, "assets")' in project))
checks.append(("InitState asynchronously loads the shared manifest", "openfl.utils.Assets.loadLibrary('shared')" in init_state and "shared library manifest load complete" in init_state))
checks.append(("core setup begins only after shared manifest registration", init_state.find("shared library manifest load complete") < init_state.find("initializePortMasterGame();") and "function initializePortMasterGame():Void" in init_state))

main = read("source/Main.hx")
for marker in (
    "[PortMaster][Boot] setupGame begin",
    "[PortMaster][Boot] Save.load begin",
    "[PortMaster][Boot] camera frontend begin",
    "[PortMaster][Boot] FlxGame construction begin",
    "[PortMaster][Boot] FlxGame attached to stage",
):
    checks.append((f"startup diagnostic exists: {marker}", marker in main))

for label, ok in checks:
    print(("PASS" if ok else "FAIL") + ": " + label)
failed = [label for label, ok in checks if not ok]
if failed:
    raise SystemExit(f"{len(failed)} performance/startup check(s) failed: " + "; ".join(failed))
print(f"Verified {len(checks)} performance/startup contracts.")
