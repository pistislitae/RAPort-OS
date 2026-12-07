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

[Run47834807091](https://github.com/pistislitae/RAPort-OS/actions/runs/47834807091), source commit `9a67d30cbc4397b8fe07542dcbe1a04d7b1d8da8`:

| Original feature / behavior | Recorded result |
|---|---|
| Six custom panel plugins loaded together; original helper hashes | Scoped pass |
| Global menu New Window | Pass: creates a real new native Thunar window/XID |
| Bottom-right hotcorner | Pass: original daemon opens original launcher; no-daemon baseline does not |
| Calendar next year, event dialog and original event-store save | Pass |
| Calculator2+3=5 | Pass: actual display, not its5key |
| Control Center volume | Pass on a virtual audio sink, not physical hardware |
| Settings window and native library mapping | Pass after native Pillow build; not all Settings actions |
| Original video sample in xwinwrap/mpv | Playback pass in XRender; XFWM first-sample check failed |
| Dynamic workspaces | Add/remove still failing |
| Picom GLX original effects | Black capture rejected; no parity claim |
| RPM transaction and original profile | Install/rpm-V/hash/erase/rollback/reinstall and22-file profile apply/rollback pass in disposable Fedora |

XRender29/31 scoped checks passed; XFWM28/31. These counts describe test coverage/outcomes, **not a percentage of DesertOS parity**. A failed final incomplete-scope assertion is deliberate; build/install success alone is not acceptance. The original Settings Home may display its built-in DESERT/5.5 fallback without `/etc/lsb-release`; that label is not the OS identity of the Fedora container.

Follow-up run47837511068 selected the previously omitted original `/usr/bin/skippy-xd`, then correctly failed dependency resolution: its JPEG8 SONAME is unavailable from the default Fedora JPEG6 ABI. The next source changes build libjpeg-turbo with JPEG8 ABI natively in Fedora in the isolated dependency prefix, preserve the original overview ELF behind a process-scoped library launcher, and test Settings pages/panel actions, overview hotcorner and workspace behavior. Never fix this by symlinking JPEG6 to JPEG8 or bundling an Ubuntu library. These additional tests are not passes until verified on Actions.

## Still incomplete

- Full Settings functionality, all dock/menu/corner actions, dynamic workspaces, tiling, all original autostarts, weather and adaptive accent.
- Original Software Center depends on `apt.debfile`/python-apt/apt-get; it is **not** a functional native Fedora package manager port. No Ubuntu Python-apt runtime or replacement UI is being passed off as a solution.
- Automatic theme daemon uses ephem/location tooling and touches the original greeter theme; its behavior has not been accepted.
- Original GLX dual-Kawase blur, rounding/animations, physical GPU/devices, video login/PAM/SELinux and full boot validation.
- Custom original application sources and complete redistribution rights remain unresolved. Unchanged binary compatibility is distinct from a native custom-source rebuild.
- Required [L4ki/Blur-Glassy](https://github.com/L4ki/Blur-Glassy) is a separate KDE Plasma/Aurorae/QML source, not an XFCE plugin; a labelled GTK palette adaptation is not proof of this requirement or original DesertOS parity.

## Build/test and safety

Main workflow: **Repair original Desert features and test private Fedora RPM** (`desert-feature-repair.yml`), manual dispatch only. It verifies/extracts/builds, tests original integrated UI in bounded rendering modes, seals evidence/RPM, and refuses an all-scoped pass if required tested behavior still fails. Native-only Docker build cache contains no ISO/original assets/credentials. Evaluation RPMs are private, unsigned and **not production-ready**. No automatic PAM/LightDM/system service enablement.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/check_repository.py
```

For an authorized isolated evaluation, the packaged `desert-original-profile` adapter applies/rolls back only explicitly allowed original user configuration paths from a logged-out TTY. It refuses unsafe symlinks, unapproved destinations and silent overwrite of user edits. Do not treat container transaction tests as daily-driver installation approval.

See [exact-port requirements](docs/EXACT-DESKTOP-PORT.md), [original binary review](docs/ORIGINAL-BINARY-COMPATIBILITY.md) and the workflow source for boundaries. Earlier add-on/visual/compose workflows and documentation remain historical tooling; they do **not** fulfill the original-port acceptance criteria and are not instructions to build another ISO.

Credentials/private Drive identifiers must never enter source, public variables, workflow inputs, logs, URLs or artifacts. Do not run secret-bearing workflows on untrusted PR code. No service-quota, unlimited-free-use or billing guarantee is implied.
