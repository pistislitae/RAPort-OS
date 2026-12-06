# Collecting missing DesertOS components

The manual workflow `extract-components.yml` downloads the previously reviewed official
ISO on a Fedora45 GitHub runner, validates its SHA256, and selectively extracts:

- custom panel plugin libraries and descriptors (menu/global menu, weather, control center, datetime, app);
- adaptive-theme programs, compositor wrapper, workspace/corner helpers;
- system/default XFCE config, relevant autostarts/services, custom shared resources;
- theme files, icon inheritance descriptors, two reference wallpapers;
- candidate source files, build definitions and license files if present;
- package metadata and native Fedora package availability.

It does NOT execute upstream binaries/scripts, use ldd or chroot, or copy them into
Fedora system paths. ELF dependencies/symbol versions are read with readelf.
A filename ending in .c/.py is only a candidate: the report does not promise complete
buildable source exists. Full video media and duplicate font/icon bundles are omitted.

Raw extracted files and full binary strings are placed in an encrypted transfer bundle.
Only the recipient PUBLIC key enters the workflow. The private key stays with the agent/user.
Public artifact metadata reports locations, hashes and ELF dependencies, not service keys.

## Terminal alternative (Fedora)

Run on a machine with enough space (~8 GB free recommended). This collects official
ISO data, not your installed machine's browser/network/user profiles:

```bash
sudo dnf install -y git python3 python3-pynacl 7zip squashfs-tools binutils file tar gzip
git clone https://github.com/pistislitae/RAPort-OS.git
cd RAPort-OS
python3 scripts/extract_desert_components.py --local
```

Upload only `artifacts/deep-iso-review/desert-components-review.tar.gz` privately to
the agent, not as a public issue/commit. Inspect before redistributing upstream assets.
Do not execute the extracted Ubuntu .so/programs or replace Fedora system libraries.

## Results and remaining video helper

See [COMPONENT-CROSS-CHECK.md](COMPONENT-CROSS-CHECK.md) for verified findings.
The initial extraction and Fedora SONAME probe succeeded. A supplemental ISO download
was rejected for SHA256 mismatch before extraction; the expected hash was NOT changed.
The video-wallpapers executable is not present in the verified initial review bundle.
For an optional fixed-path collection on an installed/live DesertOS system, run
`python3 scripts/collect_video_wallpaper_helpers.py` and share its small output privately.
This script is not a port/installer and never runs the collected helpers.
