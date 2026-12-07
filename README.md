# RAPort OS — Fedora 45 XFCE

Public build tooling for an in-progress **original DesertOS desktop port to Fedora 45 XFCE/X11**. Full parity is not yet achieved.
Current delivery is installable add-on RPMs and optional per-user tweaks, **not a new ISO** or a change to Fedora identity. Historical compose workflows remain manual and are not invoked by add-on builds.

## Current acceptance: exact original DesertOS desktop port

The target is the **original DesertOS desktop appearance and behavior on Fedora 45 Spin XFCE/X11**, not a look-alike or replacement RAPort apps. See [exact-port requirements and the expanded original ISO extraction](docs/EXACT-DESKTOP-PORT.md). The add-on milestone below is not fulfillment of full DesertOS parity. No new ISO is requested.

## Fedora 45 Spin XFCE add-ons (earlier independent milestone)

Use the manual **Build Fedora45 XFCE add-ons (no ISO)** workflow. It builds native RPM/SRPM packages for upstream AppMenu + GTK3 exporter/registrar, original RAPort date/calendar and video helpers, source-built xwinwrap, L4ki Blur-Glassy Plasma data and a separately labelled GTK3 palette adaptation. Blur-Glassy is a Plasma theme, not an XFCE application. No private input or repository secret is required by this workflow.

See [installation and limitations](docs/ADDONS-FEDORA45.md) and [component source/status inventory](docs/component-status.json). Packages are unsigned evaluation builds; a green workflow is bounded smoke evidence, **not full DesertOS parity, password-login, video-greeter or physical-GPU certification**. Explicit per-user opt-in is required; the RPMs do not replace a panel, compositor or greeter automatically.

Resource controls: manual dispatch, single concurrent add-ons job, two upstream compiler workers, 45-minute job timeout, three-day artifact retention. GitHub service limits still apply.

## Execution environment

All source checks, source import, DNF packages, XFCE components, Xvfb and ISO inspection
run inside **`container: fedora:45`**. Standard GitHub-hosted Linux VM labels are Ubuntu
because GitHub does not supply a Fedora-hosted label. The desktop userland is Fedora,
not Ubuntu. Artifacts include the actual `/etc/os-release`, installed RPMs and renderer.
The container shares the host kernel and is not a fully booted Fedora Spin VM.

## Public source / private inputs

- This repository starts with a clean history. Earlier private development history is not published.
- Source archive identifiers exist only as encrypted repository Actions secrets:
  `RAPORT_SOURCE_FILE_ID` and `RAPORT_PREVIOUS_FILE_ID`.
- No personal access token, browser profile, network profile, raw backup or upstream
  unlicensed/private theme/font bundle is committed or published as a plaintext artifact. Public-source, licensed themes such as L4ki Blur-Glassy may be packaged with license and source attribution.
- Desktop jobs fetch source into a disposable runner, select only visual assets through
  a strict allowlist, and remove the raw archives. Only demo-account screenshots and
  clean-room diagnostic logs are published.
- Imported DESERT asset licenses remain upstream-owned; RAPort's MIT license covers
  newly written code only. Imported assets are not redistributed in a release bundle.

Do not put private Drive URLs/identifiers in source, issues, public variables or workflow inputs.
Do not run workflows with secrets on untrusted pull-request code. The visual workflow is manual only.

## Workflows

1. **Source checks (Fedora)** — Python compilation, shell syntax, credential/source-link
   scans, and eight unit tests. Runs on push/PR and as a prerequisite to visual testing.
2. **Fedora 45 XFCE visual validation** — manual; three profiles:
   - 1920×1080, Picom XRender (no blur).
   - 1366×768, native XFWM compositor.
   - 1920×1080, experimental GLX blur on software rendering.
3. **Audit official DesertOS ISO** — manual approval, approximately 3.3 GB download;
   verifies upstream SHA256 and inventories SquashFS without executing upstream binaries.

The visual workflow installs and rolls back the per-user configuration before launching
XFCE components, D-Bus and Xvfb as a non-root user. A passing job captures:

- `01-desktop.png`
- `02-files.png`
- `03-control-center.png`
- `04-applications.png`

`result.json` is written only after core processes, four panels, application windows,
resolution and non-blank screenshots pass checks. A smoke-test pass is **not** a claim
of pixel-identical DesertOS appearance or physical GPU validation.

## Features and explicit substitutions

Implemented candidate: selected original DESERT theme/icons/font, four-panel layout,
left window controls, launcher shortcuts, original static fallback wallpaper, and a new
GTK RAPort Control Center opening native Fedora settings tools.

Not yet equivalent to upstream: global application menu, actual Desert custom panel
plugins, weather, adaptive accent, video wallpaper, Cortile, live dock grouping/pinning,
and upstream exclusive apps. These need source/license review and Fedora rebuilds.
The current center dock is native panel launchers, not an upstream docklike plugin.

## Running

Repository owner: configure both source secrets, then run the visual workflow from Actions.
Source locks in `sources.lock.json` must match the reviewed inputs.

```bash
gh workflow run fedora-visual.yml --repo OWNER/RAPort-OS
gh workflow run audit-upstream.yml --repo OWNER/RAPort-OS -f approve_download=true
gh run list --repo OWNER/RAPort-OS
bash scripts/collect-artifacts.sh OWNER/RAPort-OS RUN_ID
```

The agent can download screenshot/log artifacts into its workspace. Raw asset bundles
are intentionally never uploaded as public artifacts.

## Installing on Fedora (only after successful CI and review)

Use a disposable Fedora 45 XFCE/X11 account or VM first. Obtain permitted source assets
privately, import with `scripts/import_assets.py` into `payload`, and install dependencies:

```bash
bash scripts/install-dependencies.sh
```

Log out of XFCE completely; from a text console as the same normal user:

```bash
python3 scripts/install.py check
python3 scripts/install.py install --assets payload --profile native --width 1920 --height 1080
# After testing, optional: --profile xrender or --profile glass
# Rollback, also while fully logged out:
python3 scripts/install.py rollback
```

The installer refuses root, wrong Fedora versions, active XFCE components and unsafe
configuration symlinks. Managed paths are backed up under `~/.local/state/raport-os`.
No `/etc`, network, SELinux, lock-screen or distribution-identity settings are imported.
DNF packages remain installed on rollback.

## Current status

**Verified:** source checks, three Fedora45/XFCE/Xvfb desktop profiles, and official ISO
audit completed successfully. Twelve runtime screenshots and three result.json files
were retrieved. See [docs/STATUS.md](docs/STATUS.md) for run links, tested commit,
known visual differences, and validation limits. This remains a baseline appearance
port, not a production-ready or pixel-identical DesertOS replica.
Standard public runners may avoid private-runner usage charges, but an account-wide
payment restriction can still require action by the account owner.

## References

- https://sites.google.com/view/desertoslinux
- https://sourceforge.net/projects/desert-os-linux/files/release/
- https://docs.github.com/en/billing/concepts/product-billing/github-actions

Screenshot/log retention is three days. Audit artifacts are retained seven days.
No screenshot has been generated by an image model or presented as a real build result.

## Missing components: verified extraction and static cross-check

[Component audit and limitations](docs/COMPONENT-CROSS-CHECK.md) · [Repeatable encrypted extraction / terminal commands](docs/EXTRACT-COMPONENTS.md).
Core plugin/accent files were obtained from the checksum-verified official ISO; native
Fedora SONAME providers were probed in Actions. This is not runtime integration.
A supplemental video-helper collection failed checksum validation and was rejected.
Raw third-party components are not included in this public repository.
