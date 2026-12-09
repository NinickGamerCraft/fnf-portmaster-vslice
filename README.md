# FNF PortMaster V-Slice

An experimental native ARM64 porting project targeting PortMaster handheld devices, beginning with the R36T Max.

## Upstream base

- Game: Friday Night Funkin' 0.8.6
- Upstream repository: https://github.com/FunkinCrew/Funkin
- Pinned upstream revision: `ee9d492`
- Engine/toolchain: Haxe, HaxeFlixel, Lime, and HXCPP

The upstream source is the engine baseline. The existing PortMaster LÖVE-based port is reference material for device integration only; it is not the target engine.

## Target device

The initial test device is an R36T Max with:

- Linux userspace on AArch64
- Rockchip RK3326 SoC
- Mali-G31 GPU family
- PortMaster environment

Hardware and runtime compatibility must be verified during development. A successful ARM64 build alone does not guarantee graphics, audio, input, or performance compatibility.

## Build strategy

Build and test on GitHub Actions using a native Linux ARM64 hosted runner. This avoids requiring a Linux installation on the developer's Windows PC and avoids relying on x86_64 emulation for the target binary.

The first workflow, **ARM64 Runner Check**, verifies the runner architecture and native C/C++ build tools. It does not yet compile the game.

## Planned milestones

1. Verify the native ARM64 CI environment.
2. Pin and prepare the upstream 0.8.6 source and its required dependencies.
3. Build a minimal native ARM64 executable.
4. Integrate PortMaster startup, controls, display, and audio.
5. Validate Polymod mod loading and package the port.
6. Test and optimize on the R36T Max.

## Licensing and assets

This repository does not redistribute upstream game assets. Review the upstream license and asset-specific terms before downloading, modifying, or packaging proprietary content. Any eventual PortMaster release must respect the applicable licenses and distribution permissions.

## Status

Early development — CI architecture validation.
