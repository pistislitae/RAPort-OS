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

[Run47847293989](https://github.com/pistislitae/RAPort-OS/actions/runs/47847293989), source commit `6d03ab40a17857c891fa06c619d66a31b70b050a`:

| Original feature / behavior | Recorded result |
|---|---|
| Six custom panel plugins loaded together; original helper hashes | Scoped pass |
| Global menu New Window | Pass: creates a real new native Thunar window/XID |
| Bottom-right hotcorner | Pass: original daemon opens original launcher; no-daemon baseline does not |
| Calendar next year, event dialog and original event-store save | Pass |
| Calculator2+3=5 | Pass: actual display, not its5key |
| Control Center volume | Pass on a virtual audio sink, not physical hardware |
| Settings window/native library mapping, Home and Wallpapers | Scoped passes; Video Wallpapers exits1 and blocks later page tests |
| Original video sample in xwinwrap/mpv | Numeric playback progress passes in both XRender and XFWM |
| Dynamic workspaces | Add/remove still failing |
| Picom GLX original effects | Black capture rejected; no parity claim |
| RPM transaction and original profile | Install/rpm-V/hash/erase/rollback/reinstall and23-file profile apply/rollback pass in disposable Fedora |

Both XRender and XFWM completed31/44 scoped checks successfully,13failed and none missing. These failures include later Settings tests blocked by the Video page exit, and an overview test with an incorrect corner-mapping assumption; they are not proof of13independent broken components. These counts describe test coverage/outcomes, **not a percentage of DesertOS parity**. A failed final incomplete-scope assertion is deliberate; build/install success alone is not acceptance. The original Settings Home may display its built-in DESERT/5.5 fallback without `/etc/lsb-release`; that label is not the OS identity of the Fedora container.

Source-only native JPEG8 build passed211upstream CTests. The unchanged original skippy ELF uses an isolated Fedora-built JPEG8 dependency and per-process launcher; no JPEG6→8 symlink or Ubuntu library. RPM rollback preserves23original profile files and2byte-identical preexisting native/shared paths while erasing every newly introduced payload file. Package hashes, including native dependencies, remain verified.

Run47841276276 was incorrectly green after a diagnostic crash; **not accepted as a runtime pass**. Fixed in6d826ff: use absolute isolated native interpreter; an independent fail-closed contract, sealer recomputation and final workflow assertion require completed status and every mandatory test. Crashed/missing/partial checks must never count as passes.

[Active follow-up47852738688](https://github.com/pistislitae/RAPort-OS/actions/runs/47852738688), code268eec025ca001cd4e722b44538cd0929814cfeb, is NOT yet runtime-verified. It uses the actual original corner configuration (system menu top-left, skippy top-right, xfdashboard bottom-left, launcher bottom-right); tests native workspace growth with two normal windows so the first workspace stays occupied; isolates Settings Video last so independent pages/actions can be tested; adds native Mesa/GStreamer dependencies and GL diagnostics. The corrected contract contains45required checks.64local unit tests passed, not a substitute for runtime evidence.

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
