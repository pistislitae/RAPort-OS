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

**Failed-only repair:** GStreamer identified the absent exact original `/usr/share/desert-lightdm/themes/desert/img/video/movie.mp4`. The stage now requires its original6,141,570bytes/SHA256 `f3c676c8f486c1bc67f2c24ea5518fdf330db2d016b8a19adadac150d724905a`; no substitute video. [Focused run47956375291](https://github.com/pistislitae/RAPort-OS/actions/runs/47956375291), code `03c1ff04e9e77a2eeb7bbf0a5a5f1a7383b2b308`, is pending acceptance. It does NOT re-execute previously passed feature actions. Its report explicitly distinguishes current checks from `retained-not-retested` records pinned to the preceding report and unchanged original helper hashes. Do not describe retained passes as fresh reruns.66local unit tests pass; runtime outcome not yet known.

The external L4ki/Blur-Glassy Plasma theme and GTK palette adaptation were removed at user direction: no matching component was identified in the reviewed39,780-file original inventory, live inventory or1,639-file reference archive. See [inspection receipt](docs/excluded-external-theme.json). This is not a new DesertOS requirement.

Native JPEG8 passed211upstream CTests; original skippy ELF is unchanged with process-scoped native dependencies. RPM transaction/install/hash/erase/reinstall and23-file profile apply/rollback passed;2identical preexisting native/shared files are preserved. No Ubuntu runtime libraries or JPEG6→8 symlink.

Run47841276276's earlier false green is NOT accepted as runtime proof. The independent required-check/completion contract, sealer recomputation and workflow gate reject missing checks/crashes. GLX black captures remain rejected. Original Settings Home's DESERT/5.5 fallback is not Fedora container identity.

## Still incomplete

- Full Settings functionality, all dock/menu/corner actions, tiling, all original autostarts, weather and adaptive accent.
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
