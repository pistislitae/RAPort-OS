# Acceptance target: original DesertOS desktop on Fedora 45 Spin XFCE/X11

The user's target is the original desktop's appearance AND behavior, not a Desert-inspired theme or replacement RAPort applications. The earlier add-on RPMs are useful independent builds but do not satisfy this target. The previously requested external Plasma theme has been removed at user direction after no matching original component was found in reviewed DesertOS inventories.

## New original-source extraction

Manual workflow: **Re-extract original DesertOS desktop for exact Fedora port**.

The official ISO remains locked to SHA256 `d217de2c2d1f96025d90c12fcfaa8a0977b64df6c0a3ee429783360e57e20c8d`. The checksum file and actual ISO must both match. No checksum downgrade, old Fedora release, Ubuntu runtime substitution or unsigned upstream authenticity claim.

Compared with earlier extraction this selects complete themes/icons/fonts/backgrounds/video/sounds, original greeter code and media, XFCE plugins and settings, compositor configuration, default-account/skel desktop data, desktop helper programs, package ownership data and broader license notices. Regular files are collected as static review data; symlinks are inventoried, not blindly recreated.

All selected regular files must fit the 2 GiB extraction budget or extraction fails explicitly. That is a desktop-layer selection, not a copy of the entire Ubuntu OS. Full original assets stay only on the disposable runner; a compact source/license/manifest report is encrypted with the existing recipient public key before publication (16 MiB compressed maximum, one-day retention). No personal backup is used and no original component is executed. The ISO and extracted bulk are not downloaded into the agent workspace. Re-extraction alone is not a Fedora build.

## Required port results, not substitute acceptance

| Feature | What must be established |
|---|---|
| Themes/icons/fonts/wallpaper/cursors | Original assets located and hashed; redistribution rights and exact active variant established; Fedora paths resolved |
| Six custom panel plugins | Matching corresponding source, dependencies and license; native Fedora build; real panel behavior, not a renamed upstream alternative |
| Desert Time/calendar | Original behavior and data handling; original source/compatible port, not the RAPort sample calendar |
| Global menu | Original plugin behavior, GTK/Qt/application coverage; upstream AppMenu is not automatically the custom fork |
| Accent/control/weather/menu | Original custom functionality, not placeholder launchers |
| Compositor | Exact options/features, blur/rounding/animation and runtime dependencies, tested in Fedora X11 |
| Video wallpaper | Original controller/settings/media behavior, layering, multi-monitor, CPU/GPU limitations documented |
| Video login | Original greeter/theme/media identified; Fedora dependencies, SELinux and LightDM/PAM boundary reviewed; test authentication separately |
| Corners/workspaces/tiling/autostart | Original keybindings and logic, no Ubuntu package-manager/system-service assumptions |

## Non-negotiable distinctions

- Extraction does not recover missing C/Vala/Rust source from ELF.
- Copying a compiled Ubuntu `.so` into an RPM is not a native rebuild or compatibility proof. A separately isolated [original-binary compatibility pilot](ORIGINAL-BINARY-COMPATIBILITY.md) now tests whether original modules actually load with Fedora libraries; this path is not dismissed merely because the build originated on Ubuntu.
- A SONAME provider match is not ABI or feature acceptance.
- Original assets with unresolved licenses are not committed to a public repository.
- No source missing feature is silently replaced and then counted as identical.
- Exact parity remains unproven until original components have per-feature evidence on Fedora.

Historical RPM and VM successes remain valid only for their documented scopes. The original custom-plugin build and exact parity must not be presented as completed while corresponding source, licensing or runtime evidence is missing.


## Failed-only follow-up and capture diagnostics

The required45-behavior contract is unchanged. Previously accepted original-helper evidence is pinned by baseline receipt/hash and explicitly marked retained-not-retested in focused Settings runs. Native Fedora OpenH264/GStreamer packages are required for the exact original H.264 High Profile movie; the unchanged video is never transcoded/replaced to hide a decoder failure.

A separate `glx-only` manual workflow input targets the still-unsuccessful rendering mode without retesting passed XRender/XFWM feature actions. Its root-black capture diagnostic tries reading the actual XComposite overlay through native X11/GDK. Both are actual screen pixels, not reconstruction/reference substitution. A black overlay is still rejected. Merely obtaining a visible GLX frame would not establish all effects/animation/GPU parity. The same complete45-behavior contract is required for a GLX scoped pass.
