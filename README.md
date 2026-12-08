# Original DesertOS desktop → Fedora45 XFCE/X11

An **in-progress port of the original DesertOS desktop layer onto an existing Fedora45 Spin XFCE/X11 installation**. Not a new ISO, a look-alike theme, or replacement RAPort applications presented as DesertOS originals. Full appearance/functionality parity has **not** been achieved.

## Current method

- Verify the locked official ISO SHA256 before extraction on disposable GitHub Actions runners.
- Stage original panel plugins, application/helper ELFs, configuration and assets. Original runtime ELF bytes stay unchanged; hashes are verified again after RPM installation.
- Resolve Fedora-native library providers. Do not bundle Ubuntu runtime libraries or replace Fedora system Python/libraries.
- Build upstream CPython3.14.4, PyGObject/pycairo and Pillow from source on Fedora for the original compiled Settings application. A per-process compatibility launcher selects that isolated native dependency prefix; it is **not** a replacement Settings UI or a rebuild of unavailable custom application source.
- Test actual original UI and actions in a networkless, unprivileged Fedora45/X11/Xvfb container. The GitHub runner may have an Ubuntu host kernel; the tested userland is Fedora. This is not a booted physical Fedora Spin/GPU/login test.
- Keep uncleared original assets, screenshots and evaluation RPM encrypted for the authorized recipient. Do not publicly redistribute original data without resolving rights.

## Latest verified functional milestone

[Run47852738688](https://github.com/pistislitae/RAPort-OS/actions/runs/47852738688), original code `268eec025ca001cd4e722b44538cd0929814cfeb`: **44 of45 mandatory scoped checks pass on BOTH XRender and XFWM; none missing. Only `original_settings_page_video_wallpapers` fails.** This is not a percentage of desktop parity.

Newly proven: all nine safe original Settings pages; real panel-height xfconf changes28→29→28 through original Settings; top-left original system menu; top-right original skippy overview; native dynamic workspace growth/shrink2→3→2 with an anchored two-window fixture. Earlier proven original global menu, calendar, calculator, virtual volume, launcher, six simultaneous plugins and numeric wallpaper-video progress remain accepted within their recorded scopes.

**Failed-only repair accepted:** [Run47959209996](https://github.com/pistislitae/RAPort-OS/actions/runs/47959209996), code `6f54fb8636baba5ce63690bce1aa584541e04d4a`, passes the formerly failed Video Wallpapers page on BOTH XRender and XFWM. Exact original movie SHA/size match; native GStreamer decode exits0; original page is visible and original process stays alive. Fixes: missing original6,141,570-byte movie, Fedora OpenH264 plugin, and native H.264 parser for MP4 AVC→byte-stream negotiation. No replacement/transcode of original video or Settings UI.

The45-check contract is now covered by **10 current checks and35 explicitly retained-not-retested passes per mode**, sourced to the preceding report and unchanged original helper hashes. This is NOT45fresh reruns or full desktop parity. The newly accepted page check is not proof of every Add/Apply/Stop/Plymouth/media-library action.76local unit tests and repository safety101sourcefiles pass on subsequent diagnostic code. Native codec dependencies are explicit in the RPM. Latest authenticated downloaded evaluation RPM:60,315,565encrypted bytes, with sealed SHA and decrypted plain SHA both verified.

**Original Cortile accepted in bounded scope:** [47965291855](https://github.com/pistislitae/RAPort-OS/actions/runs/47965291855) passes actual two-native-window tiling, left/right layout geometry changes and exact geometry restoration, plus original process liveness. Two bottom-left corner passes from47963587831 are explicitly retained, not rerun. Four current + two retained checks with nine required setup checks, not45fresh or all Cortile actions. Original bottom-left daemon launches native Xfdashboard; no full overview/theme parity asserted.

**GLX is NOT visually accepted:** workflow47962691017 passed45functional checks but Panel screenshot still displayed Home. Five actual visual trials47964599022 (unchanged/stencil/fence/no-frame-pacing/combined) ALL returned identical Home/Panel image SHA/RGB0 and Home OCR. [47966646086](https://github.com/pistislitae/RAPort-OS/actions/runs/47966646086) is active, outcome unknown: compare GDKroot/overlay, fresh native XGetImage and shared framebuffer XWD on unchanged original GLX config. A single consistent source must pass both actual page headings and changed pixels. No reconstructed scene, reference substitution, XRender substitution or effects removal. Even passing readback diagnosis is not physical-GPU/all-effects parity.

The external L4ki/Blur-Glassy Plasma theme and GTK palette adaptation were removed at user direction: no matching component was identified in the reviewed39,780-file original inventory, live inventory or1,639-file reference archive. See [inspection receipt](docs/excluded-external-theme.json). This is not a new DesertOS requirement.

Native JPEG8 passed211upstream CTests; original skippy ELF is unchanged with process-scoped native dependencies. RPM transaction/install/hash/erase/reinstall and23-file profile apply/rollback passed;2identical preexisting native/shared files are preserved. No Ubuntu runtime libraries or JPEG6→8 symlink.

Run47841276276's earlier false green is NOT accepted as runtime proof. The independent required-check/completion contract, sealer recomputation and workflow gate reject missing checks/crashes. GLX black captures remain rejected. Original Settings Home's DESERT/5.5 fallback is not Fedora container identity.

## Still incomplete

- Full Settings actions/media selection/apply/Stop/Plymouth and complete original media inventory, all dock/menu/corner actions, tiling, all original autostarts, weather and adaptive accent.
- Original Software Center depends on `apt.debfile`/python-apt/apt-get; it is **not** a functional native Fedora package manager port. No Ubuntu Python-apt runtime or replacement UI is being passed off as a solution.
- Automatic theme daemon uses ephem/location tooling and touches the original greeter theme; its behavior has not been accepted.
- Original GLX dual-Kawase blur, rounding/animations, physical GPU/devices, video login/PAM/SELinux and full boot validation.
- Custom original application sources and complete redistribution rights remain unresolved. Unchanged binary compatibility is distinct from a native custom-source rebuild.

## Build/test and safety

Main workflow: **Repair original Desert features and test private Fedora RPM** (`desert-feature-repair.yml`), manual dispatch only. It verifies/extracts/builds, tests original integrated UI in bounded rendering modes, seals evidence/RPM, and refuses an all-scoped pass if required tested behavior still fails. Native-only Docker build cache contains no ISO/original assets/credentials. Evaluation RPMs are private, unsigned and **not production-ready**. No automatic PAM/LightDM/system service enablement.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/check_repository.py
```

For an authorized isolated evaluation, the packaged `desert-original-profile` adapter applies/rolls back only explicitly allowed original user configuration paths from a logged-out TTY. It refuses unsafe symlinks, unapproved destinations and silent overwrite of user edits. Do not treat container transaction tests as daily-driver installation approval.

See [exact-port requirements](docs/EXACT-DESKTOP-PORT.md), [original binary review](docs/ORIGINAL-BINARY-COMPATIBILITY.md) and the workflow source for boundaries. Earlier add-on/visual/compose workflows and documentation remain historical tooling; they do **not** fulfill the original-port acceptance criteria and are not instructions to build another ISO.

Credentials/private Drive identifiers must never enter source, public variables, workflow inputs, logs, URLs or artifacts. Do not run secret-bearing workflows on untrusted PR code. No service-quota, unlimited-free-use or billing guarantee is implied.
