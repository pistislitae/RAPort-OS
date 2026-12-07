# Add-ons RPM — Fedora 45 Spin XFCE / X11

This delivery is not an ISO. Build only in the public Actions workflow `Build Fedora45 XFCE add-ons (no ISO)`. No private archive, token, theme bundle from a personal backup, or Ubuntu ELF is an input.

## Packages

| Package | Origin and scope |
|---|---|
| `blur-glassy-plasma-theme` | L4ki's original GPLv3 theme data. For Plasma, NOT a working XFCE plugin. No Plasma runtime dependency is added. |
| `blur-glassy-xfce-adaptation` | Explicitly named GTK3 palette adaptation from the pinned L4ki theme; not identical Plasma SVG rendering or native background blur. |
| `raport-xfce-appmenu` | Vala Panel AppMenu upstream tag 25.04, pinned commit, compiled natively with XFCE integration, GTK3 exporter and D-Bus registrar. Not the DesertOS custom fork. |
| `raport-xwinwrap` | Native source build; retains full source permission notice. Renamed executable avoids replacing another xwinwrap installation. |
| `raport-xfce-addons` | Original MIT clock/calendar panel plugin and opt-in user helpers. NOT Desert Time source, no alarm/reminder parity claim. |

All binary and source RPMs are unsigned evaluation builds. Validate SHA256SUMS and provenance against a trusted Actions run. SRPMs include the source used to build each package, attribution and build instructions. CI smoke evidence is distinct from full feature acceptance.

## Installation after a successful workflow

1. Download the `fedora45-xfce-addons-rpm` artifact from this repository's successful workflow. Extract it locally, review `build-provenance.json`, `runtime-result.json` and source RPMs.
2. Verify `sha256sum -c SHA256SUMS`.
3. On **Fedora 45 x86_64 XFCE/X11**, install only the runtime RPMs (not `.src.rpm`, not debug RPMs):

```sh
sudo dnf install ./raport-xwinwrap-*.x86_64.rpm ./raport-xfce-addons-*.x86_64.rpm ./raport-xfce-appmenu-*.x86_64.rpm ./blur-glassy-xfce-adaptation-*.noarch.rpm
```

Do not use `--nodeps`, disable GPG repository checks, convert Ubuntu binaries or install another release's RPM. These local evaluation RPMs are not signed; upstream Fedora repository signature checks stay enabled. The optional Plasma-data RPM is not needed for XFCE.

No `%post` changes user settings, login manager, compositor, panel layout or system authentication. Installing these packages does not by itself apply the DesertOS appearance. Existing desktops are not replaced.

## Clock/calendar

Right-click XFCE panel → Panel → Add New Items → **RAPort Date and Calendar**. Click the date to open the GTK calendar. This is an original plugin; event storage, alarms and complete Desert Time behavior are not implemented.

## Global menu (opt-in)

```sh
raport-addons enable-globalmenu-session
```

Add **AppMenu Plugin** using panel preferences and log out/in. The owned per-user `~/.config/xfce4/xinitrc` wrapper exports the GTK3 module and delegates to Fedora's normal startup script. It refuses to overwrite an existing custom startup script. After confirming the panel receives menus, you may set `/Gtk/ShellShowsMenubar` and `/Gtk/ShellShowsAppmenu` to true in the xsettings channel to avoid double menus; record and restore their previous values when reverting. GTK4/libadwaita, Electron, client-side header bars, Java, Qt and sandboxed apps are not universally supported. Do not hide application-local menus until compatibility is checked. To revert, remove the panel plugin and run:

```sh
raport-addons disable-globalmenu-session
```

Log out/in again. Existing third-party global menu installations must be reviewed before installing; no forced overwrites are supported.

## Video wallpaper (opt-in, desktop only)

Use a trusted **local** video file supported by Fedora's mpv codecs; no media is downloaded. Start in a terminal first:

```sh
raport-addons video /absolute/path/to/video.webm
```

Ctrl-C stops that helper's process group only. This implementation uses software decoding by default and muted playback; physical GPU acceleration is not certified. Monitor coverage, desktop icon layering, fullscreen applications and power consumption require testing on the actual workstation. XFCE's own desktop window can cover an embedded desktop video; do not call a moving hidden window successful visible wallpaper. The package does not kill xfdesktop or delete its configuration.

Optional autostart: create `~/.config/raport-addons/video.json` containing `{"file":"/absolute/path/to/video.webm"}`, then:

```sh
raport-addons enable-video-autostart
# Revert:
raport-addons disable-video-autostart
```

## Blur-Glassy adaptation

Choose **Blur-Glassy-XFCE** in XFCE Appearance → Style. Record the previous style first so it can be restored. GTK3 panel transparency is not background blur. No Plasma plugin can run directly in xfce4-panel. Picom integration and precise rounded/blur behavior remain a separate validation task; no compositor is replaced automatically.

## Video login / remaining gaps

Video login is **not implemented or validated by these RPMs**. Existing LightDM authentication, PAM, SELinux policy, greeter and lock screen are left untouched. Desktop wallpaper is not proof of video login. A separately tested greeter integration is required before exposing it to a login screen.

The private audit identified custom DesertOS menu, control center, datetime, globalmenu, weather, theme daemon, corners, workspace helpers and many other utilities. Several are only supplied as Ubuntu ELF, with no confirmed corresponding source/license. They are not republished or mislabelled as rebuilt native Fedora components. Source acquisition and per-feature runtime tests remain required for exact parity. Existing upstream Fedora weather/dock/Whisker plugins can be used as clearly labelled alternatives, not claimed to be the DesertOS fork.

## Resource/privacy limits

Manual dispatch only, one job at a time, two compiler workers, bounded runtime, artifact retention three days. No ISO job is dispatched by the add-ons workflow. Workspace receives only compact evidence unless RPM retrieval fits an explicit transfer budget. Public runners and artifacts still have service limits; this is resource control, not a guarantee of unlimited usage.
