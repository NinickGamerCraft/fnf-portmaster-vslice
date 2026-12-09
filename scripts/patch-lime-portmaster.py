#!/usr/bin/env python3
"""Apply the PortMaster-only KMSDRM + GLES2 patch to the pinned Lime checkout.

This runs only inside the ARM64 GitHub Actions job. It does not modify the
upstream Lime repository or any desktop build configuration outside this job.
"""
from pathlib import Path
import sys

lime = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
project = lime / "project"
sdl_root = project / "lib" / "sdl"

required = [
    project / "Build.xml",
    project / "lib" / "glad-files.xml",
    project / "lib" / "sdl-files.xml",
    sdl_root / "src" / "video" / "kmsdrm" / "SDL_kmsdrmvideo.c",
    sdl_root / "src" / "video" / "kmsdrm" / "SDL_kmsdrmdyn.c",
    sdl_root / "src" / "video" / "kmsdrm" / "SDL_kmsdrmopengles.c",
    sdl_root / "src" / "video" / "kmsdrm" / "SDL_kmsdrmevents.c",
    sdl_root / "src" / "video" / "kmsdrm" / "SDL_kmsdrmmouse.c",
]
missing = [str(p) for p in required if not p.is_file()]
if missing:
    raise SystemExit("Pinned Lime/SDL checkout is missing required files:\n" + "\n".join(missing))

def replace_once(path: Path, old: str, new: str) -> None:
    data = path.read_text()
    if new in data:
        return
    count = data.count(old)
    if count != 1:
        raise SystemExit(f"{path}: expected exactly one patch anchor, found {count}: {old!r}")
    path.write_text(data.replace(old, new, 1))

# Compile Lime's OpenGL bindings through its GLES loader on this ARM64 job.
build = project / "Build.xml"
replace_once(
    build,
    '<compilerflag value="-DLIME_OPENGL_GL" if="windows || mac || linux" />',
    '<compilerflag value="-DLIME_OPENGL_GL" if="windows || mac" />\n'
    '\t\t\t<compilerflag value="-DLIME_OPENGL_GLES2" if="linux" />',
)
replace_once(
    build,
    '<lib name=\'-ludev\' />',
    '<lib name=\'-ludev\' />\n'
    '\t\t\t\t<lib name="-lEGL" />\n'
    '\t\t\t\t<lib name="-lGLESv2" />',
)

# Build glad's GLES2 loader instead of the desktop GL loader for Linux here.
glad = project / "lib" / "glad-files.xml"
replace_once(
    glad,
    '<file name="${NATIVE_TOOLKIT_PATH}/glad/src/gl.c" if="windows || mac || linux" />',
    '<file name="${NATIVE_TOOLKIT_PATH}/glad/src/gl.c" if="windows || mac" />',
)
replace_once(
    glad,
    '<file name="${NATIVE_TOOLKIT_PATH}/glad/src/gles2.c" if="android || rpi" />',
    '<file name="${NATIVE_TOOLKIT_PATH}/glad/src/gles2.c" if="android || rpi || linux" />',
)

# Enable SDL's KMSDRM backend with runtime-loaded libdrm/GBM. Dynamic loading
# avoids a hard link dependency on the handheld's development symlinks.
sdl_xml = project / "lib" / "sdl-files.xml"
replace_once(
    sdl_xml,
    '<section if="linux">\n\n            <compilerflag value="-I/usr/include/pipewire-0.3" />',
    '<section if="linux">\n\n'
    '            <compilerflag value="-include ${NATIVE_TOOLKIT_PATH}/custom/sdl/include/SDL_portmaster_kmsdrm_config.h" />\n'
    '            <compilerflag value="-I/usr/include/pipewire-0.3" />',
)
anchor = (
    '            </section>\n\n'
    '            <file name="${NATIVE_TOOLKIT_PATH}/sdl/src/video/yuv2rgb/SDL_yuv_rgb_lsx.c" />'
)
kms_sources = (
    '                <file name="${NATIVE_TOOLKIT_PATH}/sdl/src/video/kmsdrm/SDL_kmsdrmdyn.c" />\n'
    '                <file name="${NATIVE_TOOLKIT_PATH}/sdl/src/video/kmsdrm/SDL_kmsdrmevents.c" />\n'
    '                <file name="${NATIVE_TOOLKIT_PATH}/sdl/src/video/kmsdrm/SDL_kmsdrmmouse.c" />\n'
    '                <file name="${NATIVE_TOOLKIT_PATH}/sdl/src/video/kmsdrm/SDL_kmsdrmopengles.c" />\n'
    '                <file name="${NATIVE_TOOLKIT_PATH}/sdl/src/video/kmsdrm/SDL_kmsdrmvideo.c" />\n'
)
if kms_sources.splitlines()[0] not in sdl_xml.read_text():
    if sdl_xml.read_text().count(anchor) != 1:
        raise SystemExit("sdl-files.xml: expected exactly one Linux video-section insertion point")
    sdl_xml.write_text(sdl_xml.read_text().replace(
        anchor,
        '                <section>\n' + kms_sources + '                </section>\n\n' + anchor,
        1,
    ))

# The forced-included header is deliberately local to this patched Lime tree.
config = project / "lib" / "custom" / "sdl" / "include" / "SDL_portmaster_kmsdrm_config.h"
config.write_text(
    "#pragma once\n"
    "#define SDL_VIDEO_DRIVER_KMSDRM 1\n"
    '#define SDL_VIDEO_DRIVER_KMSDRM_DYNAMIC "libdrm.so.2"\n'
    '#define SDL_VIDEO_DRIVER_KMSDRM_DYNAMIC_GBM "libgbm.so.1"\n'
)

# Validate that the resulting project description contains the complete path.
checks = {
    "GLES2 Lime define": "-DLIME_OPENGL_GLES2",
    "GLES2 GLAD source": "glad/src/gles2.c",
    "KMSDRM video source": "SDL_kmsdrmvideo.c",
    "KMSDRM dynamic loader": "SDL_kmsdrmdyn.c",
    "EGL link": '-lEGL',
    "GLESv2 link": '-lGLESv2',
}
combined = build.read_text() + glad.read_text() + sdl_xml.read_text() + config.read_text()
for label, needle in checks.items():
    if needle not in combined:
        raise SystemExit(f"PortMaster graphics patch validation failed: {label}")
print("PortMaster KMSDRM + EGL/GLES2 patch applied and validated.")
print(f"Lime checkout: {lime}")
