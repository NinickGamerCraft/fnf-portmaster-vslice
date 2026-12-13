#!/bin/bash
XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}

if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "$XDG_DATA_HOME/PortMaster/" ]; then
  controlfolder="$XDG_DATA_HOME/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi

source "$controlfolder/control.txt"
[ -f "${controlfolder}/mod_${CFW_NAME}.txt" ] && source "${controlfolder}/mod_${CFW_NAME}.txt"
get_controls

# GO-Super reports its A/B face buttons opposite to the physical labels used
# by FNF. Normalize only this exact controller GUID so menus keep A=confirm
# and B=back; the Haxe note-lane migration performs the requested note-only swap.
GO_SUPER_GUID="190000004b4800000011000000010000"
if printf '%s\n' "$sdl_controllerconfig" | grep -q "^$GO_SUPER_GUID,"; then
  sdl_controllerconfig="$(printf '%s\n' "$sdl_controllerconfig" | sed \
    -e "/^$GO_SUPER_GUID,/s/,a:b1,/,a:__FNF_AB_SWAP__,/" \
    -e "/^$GO_SUPER_GUID,/s/,b:b0,/,b:b1,/" \
    -e "/^$GO_SUPER_GUID,/s/,a:__FNF_AB_SWAP__,/,a:b0,/")"
fi

GAMEDIR="/$directory/ports/fnfslice"
GAME_DIR="$GAMEDIR"
CONFDIR="$GAME_DIR/conf"
mkdir -p "$CONFDIR" "$GAME_DIR/mods"

if printf '%s\n' "$sdl_controllerconfig" | grep -q "^$GO_SUPER_GUID,"; then
  echo "[FNF][Input] normalized GO-Super A/B mapping for stock menu controls." >> "$CONFDIR/fnf-runtime.log"
fi

if [ ! -d "$GAME_DIR/assets" ]; then
  echo "Missing official FNF assets. Copy the 0.8.6 Linux assets folder into:"
  echo "$GAME_DIR/assets"
  pm_finish
  exit 1
fi

cd "$GAME_DIR" || {
  pm_finish
  exit 1
}

export XDG_DATA_HOME="$CONFDIR"
export XDG_CONFIG_HOME="$CONFDIR"
export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"

# R36T Max ArkOS4Clone exposes its joystick RGB ring through the mcu_led backend.
# Follow ArkOS4Clone's own LedControl implementation: detect LED_TYPE=mcu_led,
# enable GPIO 65, then invoke mcu_led with the required privileges.
MCU_LED_BIN="$(command -v mcu_led 2>/dev/null || true)"
if [ -z "$MCU_LED_BIN" ] && [ -x "/usr/bin/mcu_led" ]; then
  MCU_LED_BIN="/usr/bin/mcu_led"
fi
if [ -z "$MCU_LED_BIN" ] && [ -x "/usr/local/bin/mcu_led" ]; then
  MCU_LED_BIN="/usr/local/bin/mcu_led"
fi

LED_TYPE=""
if [ -x "/usr/local/bin/console_detect" ]; then
  LED_TYPE="$(/usr/local/bin/console_detect -s 2>/dev/null | sed -n 's/^LED_TYPE=//p' | head -n 1)"
fi

LED_LOG="$CONFDIR/fnf-runtime.log"
: > "$LED_LOG"
RUN_START_MARKER="$CONFDIR/.fnf-launch-start"
: > "$RUN_START_MARKER"
{
  echo "[FNF][LED] detected LED_TYPE=${LED_TYPE:-<empty>}"
  echo "[FNF][LED] mcu_led binary=${MCU_LED_BIN:-<not-found>}"
  echo "[FNF][LED] launcher uid=$(id -u)"
  echo "[FNF][Boot] kernel=$(uname -srmo 2>/dev/null || uname -a)"
  if [ -r /proc/meminfo ]; then
    awk '/^(MemTotal|MemAvailable|MemFree|SwapTotal|SwapFree):/ { print "[FNF][Memory] " $0 }' /proc/meminfo
  fi
  echo "[FNF][Boot] SDL_VIDEODRIVER=${SDL_VIDEODRIVER:-<auto>} SDL_AUDIODRIVER=${SDL_AUDIODRIVER:-<auto>}"
} >> "$LED_LOG"

if [ "$LED_TYPE" = "mcu_led" ] && [ -n "$MCU_LED_BIN" ]; then
  export FNF_MCU_LED_BIN="$MCU_LED_BIN"
  unset FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
  GPIO_NUM=65
  GPIO_DIR="/sys/class/gpio/gpio$GPIO_NUM"

  # PortMaster may launch as root even when sudo is installed. Prefer the
  # current privilege first; only use sudo when the process is unprivileged.
  if [ "$(id -u)" -eq 0 ]; then
    [ -d "$GPIO_DIR" ] || echo "$GPIO_NUM" > /sys/class/gpio/export 2>/dev/null || true
    for attempt in 1 2 3 4 5; do
      [ -d "$GPIO_DIR" ] && break
      sleep 0.02
    done
    echo out > "$GPIO_DIR/direction" 2>/dev/null || true
    echo 1 > "$GPIO_DIR/value" 2>/dev/null || true
    if "$MCU_LED_BIN" OFF >> "$LED_LOG" 2>&1; then
      export FNF_MCU_LED_ROOT=1
      echo "[FNF][LED] initialized as root with OFF (no breathing)." >> "$LED_LOG"
    else
      echo "[FNF][LED] mcu_led initial preset failed as root." >> "$LED_LOG"
      unset FNF_MCU_LED_BIN FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
    fi
  elif command -v sudo >/dev/null 2>&1; then
    if sudo -n sh -c 'GPIO_NUM=65; GPIO_DIR="/sys/class/gpio/gpio$GPIO_NUM"; [ -d "$GPIO_DIR" ] || echo "$GPIO_NUM" > /sys/class/gpio/export; for attempt in 1 2 3 4 5; do [ -d "$GPIO_DIR" ] && break; sleep 0.02; done; echo out > "$GPIO_DIR/direction"; echo 1 > "$GPIO_DIR/value"' >/dev/null 2>&1 &&
       sudo -n "$MCU_LED_BIN" OFF >> "$LED_LOG" 2>&1; then
      export FNF_MCU_LED_SUDO=1
      echo "[FNF][LED] initialized through sudo with OFF (no breathing)." >> "$LED_LOG"
    else
      echo "[FNF][LED] sudo initialization failed; continuing without LED feedback." >> "$LED_LOG"
      unset FNF_MCU_LED_BIN FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
    fi
  else
    echo "[FNF][LED] detected mcu_led but no root or non-interactive sudo." >> "$LED_LOG"
    unset FNF_MCU_LED_BIN FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
  fi
else
  unset FNF_MCU_LED_BIN FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
  if [ "$LED_TYPE" = "ws2812" ]; then
    echo "[FNF][LED] ws2812 detected; using safe Null backend until a verified backend is available." >> "$LED_LOG"
  else
    echo "[FNF][LED] no supported LED backend detected; using safe Null backend." >> "$LED_LOG"
  fi
fi

cleanup_led() {
  if [ "$LED_TYPE" = "mcu_led" ] && [ -n "$MCU_LED_BIN" ]; then
    if [ "${FNF_MCU_LED_ROOT:-}" = "1" ]; then
      "$MCU_LED_BIN" OFF >> "$LED_LOG" 2>&1 || true
    elif [ "${FNF_MCU_LED_SUDO:-}" = "1" ] && command -v sudo >/dev/null 2>&1; then
      sudo -n "$MCU_LED_BIN" OFF >> "$LED_LOG" 2>&1 || true
    fi
  fi
}
trap cleanup_led EXIT

echo "[FNF] launching runtime" >> "$LED_LOG"
pm_platform_helper "$GAME_DIR/Funkin" >> "$LED_LOG" 2>&1
./run_fnf.sh >> "$LED_LOG" 2>&1
GAME_EXIT_CODE=$?
echo "[FNF] runtime exited with code $GAME_EXIT_CODE" >> "$LED_LOG"
if [ -d "$GAME_DIR/logs" ]; then
  for crashlog in "$GAME_DIR"/logs/crash*.log; do
    [ -f "$crashlog" ] || continue
    [ "$crashlog" -nt "$RUN_START_MARKER" ] || continue
    echo "[FNF][CrashReport] $crashlog" >> "$LED_LOG"
    cat "$crashlog" >> "$LED_LOG"
    echo >> "$LED_LOG"
  done
fi
rm -f "$RUN_START_MARKER"
if [ "$GAME_EXIT_CODE" -ne 0 ]; then
  echo "[FNF][Crash] collecting recent kernel OOM/segfault evidence." >> "$LED_LOG"
  if command -v dmesg >/dev/null 2>&1; then
    dmesg 2>&1 | tail -n 100 | grep -Ei 'oom|out of memory|killed process|segfault|Funkin|ld-linux|memory cgroup' >> "$LED_LOG" || true
  fi
fi
pm_finish
