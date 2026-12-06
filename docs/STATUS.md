# Verified public GitHub Actions results

Public repository: https://github.com/pistislitae/RAPort-OS

Tested source commit: `50fece3ff7a64193fa45d8a660f1eecfb4cf0558`.
Results below were retrieved from GitHub Actions API and downloaded artifacts.
Subsequent documentation-only commits do not imply a new desktop test.

| Workflow | Run | Verified result |
|---|---|---|
| Source checks (Fedora) | https://github.com/pistislitae/RAPort-OS/actions/runs/47673496764 | success |
| Fedora45 XFCE/Xvfb | https://github.com/pistislitae/RAPort-OS/actions/runs/47673496753 | success, all three desktop profiles |
| Official ISO audit | https://github.com/pistislitae/RAPort-OS/actions/runs/47673498812 | success |

## Desktop smoke checks passed

- 1920×1080, XRender.
- 1366×768, native XFWM compositor.
- 1920×1080, experimental Picom GLX on software rendering.
- Installation → rollback → installation exercised before starting the desktop.
- Core XFCE components, effective four-panel config and panel windows verified.
- Thunar, GTK RAPort Control Center, and XFCE App Finder windows opened.
- Twelve PNG screenshots captured directly with xfce4-screenshooter.
- Screenshot dimensions/nonblank checks passed; result.json generated for every profile.

## Runtime identity from artifacts

```
PRETTY_NAME="Fedora Linux 45 (Container Image)"
ID=fedora
VERSION_ID=45
```

GLX renderer: llvmpipe (LLVM 23.1.5, 256 bits), Mesa 26.2.8; accelerated: no.
All job commands ran inside Fedora45 containers. The standard GitHub host VM label
is Ubuntu, but no Ubuntu desktop/userland was used for the XFCE test.

## What success does NOT establish

This is a real clean-room component-session smoke test, not a booted Fedora Spin VM.
No physical GPU performance, login/lock screen, multi-monitor, suspend/resume or
Wayland compatibility has been demonstrated.

The visual baseline is NOT a 1:1 DesertOS replica. Screenshots still show differences
in panel geometry, icon style, wallpaper/accent and application integration. Original
global-menu/weather/date/app plugins and adaptive/video wallpaper features remain
unported. GLX process success alone does not prove visible blur parity with upstream.

## Official ISO findings

The official ISO SHA256 matched its upstream checksum file. That verifies consistency
with the download host, not independent signed authenticity.

Selected SquashFS inventory: 727 entries. It contains compiled custom panel plugins
for menu, global menu, control center, datetime, weather and app integration, plus
`/usr/local/bin/desert-picom` and desktop wallpapers. These explain components missing
from the supplied backup. No Ubuntu binary was run or copied into Fedora for this test.
Source code and licensing still require review before native Fedora rebuilds.

## Privacy

The earlier development repository is preserved privately. The public repository has
clean source history. Only encrypted Actions secrets identify input archives; raw
backups, personal browser/network data and imported asset bundles are not published.
Public artifacts contain screenshots/logs from a disposable demo account only.
