# Fedora Spin Xfce laptop — release contract, NOT an installer

**Final production/full-desktop release: BLOCKED. A separate explicit provider/add-on candidate installer is available with logs; see [candidate instructions](LAPTOP-CANDIDATE-INSTALLER.md). This document does not authorize branding changes or claim complete hardware/feature acceptance.**

The supplied laptop preflight now confirms Fedora45/Xfce/X11/x86_64, Python3.15, glibc2.44 and SELinux Enforcing, with an AMD Vega GPU. These facts match the basic candidate target; driver functionality is still unverified. The one-click target is a reversible transformation of the existing installation, **not an OS reinstall**.

## Step now: read-only target facts

Download `scripts/laptop_preflight.py`, inspect it, then run as your ordinary user **inside the laptop's Xfce desktop**:

```sh
python3 laptop_preflight.py
```

This prints local JSON. It does not use root, request network access, install anything, write configuration, change SELinux or send the output anywhere. It omits username, hostname, machine ID, serial numbers, network addresses and disk UUIDs. Inspect the output before sharing it. Model names and aggregate storage/RAM figures are included for testing scope. Unknown or mismatching facts must not be treated as a match; even a full target-fact match is **not** hardware, login or compatibility acceptance.

## Private/public separation approved by the user

- Keep original assets, original helpers, private evaluation RPMs, credentials and detailed rendered evidence private/encrypted.
- Public material may contain only legally distributable installer/code and non-sensitive status summaries. Existing repository visibility is unchanged.
- A public installer must not download private artifacts using embedded credentials. Access to user-authorized original assets needs an explicitly reviewed acquisition path, hash verification and rights review. Public download availability alone is not redistribution permission.
- Original look/behavior must not be replaced by a synthetic approximation simply to pass a gate.

## Before any final one-click release

1. Complete per-behavior original-reference/Fedora comparisons and the fail-closed readiness ledger. A green container job alone cannot meet this condition.
2. Close actual-repository runtime, exact ABI, versioned dependencies, security and JPEG8 blockers. A signed historical RPM is not proof of current-repository availability or security approval; private source builds are not official repository packages.
3. Run the final installed launchers, original Software UI install/update/remove with normal PolicyKit authentication, package types/dialogs, all required Settings actions, menu applications, automation/location/scheduling and failure recovery.
4. Boot a disposable Fedora Spin Xfce VM with the target release/session, enforcing SELinux and normal login. Verify no blank login/session, correct startup order, theme automation, reboot, uninstall and restoration. This is not physical hardware acceptance.
5. With the user's explicit participation/access, test the actual laptop: display/GPU/scaling, audio/microphone, Wi-Fi/Bluetooth, brightness/power, suspend/resume, input, external display, login and SELinux. Do not infer these from llvmpipe/Xvfb or virtual audio.
6. Stage changes, show a precise plan and disk impact, snapshot typed per-user settings and original modes/ownership, then request normal scoped privilege for package operations. Do not auto-authorize PolicyKit, disable SELinux, alter PAM/LightDM blindly, replace system Python/core libraries or change global loader paths.
7. Prove install/verify/reboot/update/uninstall/rollback with the **same final artifact and default entrypoints**. Recover both interrupted installation and preexisting user profiles. Do not call a previous evaluation RPM the final installer.
8. Only after all actual acceptance gates pass, promote reviewed distributable code and offer the user's one-click installer. Keep main/release frozen and the future RAPort OS rename blocked until then.

The installer may be one-click to start, but it must not hide authentication prompts, irreversible changes or failure conditions. Nothing here claims 100% parity or changes the laptop.


## Broad-support matrix (requested; not a universal guarantee)

| Dimension | Required distinct cases | Current acceptance |
|---|---|---|
| Fedora release | Installed release, exact glibc/RPM versions and update path | Fedora45 container candidate plus user-supplied laptop target facts match; physical runtime unverified |
| Architecture | x86_64 and any separately built/verified additional architecture | Original helper compatibility only scoped x86_64; ARM unsupported/unverified |
| Session | Xfce/X11; any separate Wayland design | X11 container scope only, no Wayland equivalence claim |
| Graphics | Intel, AMD, NVIDIA, hybrid, llvmpipe; external displays/scaling | llvmpipe/Xvfb bounded tests are not physical driver acceptance |
| Desktop identity | Native apps, GTK, Qt, Electron, Flatpak, custom app icons and XDG overrides | Automatic resolver unit tests and original Software/Settings actual-window identity passed48093640913; not all apps or dock grouping/pixels |
| Lifecycle | Login, logout, reboot, suspend/resume, power loss during install | Unverified; requires real boot/install/recovery tests |
| Security | SELinux enforcing, normal PolicyKit, failed/cancelled authorization, sandbox | Unverified end-to-end; never disable security to get a pass |
| Device functions | Audio/mic, Wi-Fi, Bluetooth, brightness, hotkeys, touchpad, multi-monitor | Unverified on the user's or other physical laptops |

A device that has not been tested is **unverified**, not silently supported. Passing one laptop must not become a claim that all laptops pass. New feature packs must not regress original DesertOS behaviors or bypass install/rollback gates.

## Non-installing trials currently available

The source checkout can run the read-only preflight, the Power Tools state/plan
commands, and the opt-in native GTK add-on GUI. These do not require installing
the private evaluation RPM and do not transform the desktop. An identity plan
is read-only by default; applying it is a separate, explicit per-user operation
with rollback, not a universal desktop installer. Missing Python GI/GTK modules
must be reported rather than worked around with an unreviewed root installer.
