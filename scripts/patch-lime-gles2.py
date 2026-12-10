#!/usr/bin/env python3
"""Apply the GLES2-specific Lime/SDL changes only in the temporary CI checkout.

The workflow already enables SDL KMSDRM and registers its source files.
This patch intentionally handles only the missing GLES2 selection and makes
SDL's KMSDRM backend request an ES 2.0 context on this target.
"""
from pathlib import Path
import sys

lime = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
project = lime / "project"
build = project / "Build.xml"
glad_xml = project / "lib" / "glad-files.xml"
sdl_xml = project / "lib" / "sdl-files.xml"
sdl_config = project / "lib" / "custom" / "sdl" / "include" / "SDL_build_config.h"
sdl_kms_gles = project / "lib" / "sdl" / "src" / "video" / "kmsdrm" / "SDL_kmsdrmopengles.c"

required = [build, glad_xml, sdl_xml, sdl_config, sdl_kms_gles,
            project / "lib" / "glad" / "src" / "gles2.c"]
missing = [str(path) for path in required if not path.is_file()]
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


# Lime's Linux OpenGL binding must include glad/gles2.h, not glad/gl.h.
replace_once(
    build,
    '<compilerflag value="-DLIME_OPENGL_GL" if="windows || mac || linux" />',
    '<compilerflag value="-DLIME_OPENGL_GL" if="windows || mac" />\n'
    '\t\t\t<compilerflag value="-DLIME_OPENGL_GLES2" if="linux" />',
)
replace_once(
    build,
    "<lib name='-ludev' />",
    "<lib name='-ludev' />\n"
    '\t\t\t\t<lib name="-lEGL" />\n'
    '\t\t\t\t<lib name="-lGLESv2" />',
)

# Compile GLAD's GLES loader for Linux and retain desktop GL for Windows/macOS.
replace_once(
    glad_xml,
    '<file name="${NATIVE_TOOLKIT_PATH}/glad/src/gl.c" if="windows || mac || linux" />',
    '<file name="${NATIVE_TOOLKIT_PATH}/glad/src/gl.c" if="windows || mac" />',
)
replace_once(
    glad_xml,
    '<file name="${NATIVE_TOOLKIT_PATH}/glad/src/gles2.c" if="android || rpi" />',
    '<file name="${NATIVE_TOOLKIT_PATH}/glad/src/gles2.c" if="android || rpi || linux" />',
)

# This pinned SDL KMSDRM backend uses EGL/GLES. Its default-profile helper only
# selected ES2 for RPi/ROCKCHIP builds, not generic KMSDRM. Make KMSDRM itself
# select ES 2.0; do not falsely enable a separate ROCKCHIP video driver.
replace_once(
    sdl_kms_gles,
    "#if defined(SDL_VIDEO_DRIVER_RPI) || defined(SDL_VIDEO_DRIVER_ROCKCHIP)",
    "#if defined(SDL_VIDEO_DRIVER_RPI) || defined(SDL_VIDEO_DRIVER_ROCKCHIP) || defined(SDL_VIDEO_DRIVER_KMSDRM)",
)

# The main workflow owns these SDL config and source-list changes. Fail closed
# if the expected KMSDRM + EGL/GLES2 setup is not present before compiling.
config_text = sdl_config.read_text()
for macro in (
    "# define SDL_VIDEO_DRIVER_KMSDRM 1",
    "# define SDL_VIDEO_DRIVER_KMSDRM_DYNAMIC",
    "# define SDL_VIDEO_OPENGL_EGL 1",
    "# define SDL_VIDEO_OPENGL_ES2 1",
):
    if macro not in config_text:
        raise SystemExit(f"SDL build config is missing required target macro: {macro}")

sdl_sources = sdl_xml.read_text()
for source in (
    "SDL_kmsdrmdyn.c",
    "SDL_kmsdrmevents.c",
    "SDL_kmsdrmmouse.c",
    "SDL_kmsdrmopengles.c",
    "SDL_kmsdrmvideo.c",
):
    if source not in sdl_sources:
        raise SystemExit(f"SDL KMSDRM source is not registered: {source}")

build_text = build.read_text()
glad_text = glad_xml.read_text()
checks = {
    "Linux GLES2 compiler define": '<compilerflag value="-DLIME_OPENGL_GLES2" if="linux" />',
    "desktop GL restricted to desktop platforms": '<compilerflag value="-DLIME_OPENGL_GL" if="windows || mac" />',
    "EGL link": '<lib name="-lEGL" />',
    "GLESv2 link": '<lib name="-lGLESv2" />',
    "GLAD GLES2 source": 'glad/src/gles2.c" if="android || rpi || linux"',
    "GLAD desktop source excludes Linux": 'glad/src/gl.c" if="windows || mac"',
}
combined = build_text + glad_text
for label, needle in checks.items():
    if needle not in combined:
        raise SystemExit(f"GLES2 patch validation failed: {label}")

if "SDL_VIDEO_DRIVER_KMSDRM)" not in sdl_kms_gles.read_text():
    raise SystemExit("KMSDRM does not default to an OpenGL ES context")

print("PortMaster GLES2 patch applied and validated.")
print(f"Lime checkout: {lime}")
