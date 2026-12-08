# Verified status — original DesertOS on Fedora45 XFCE/X11

Not a new ISO, a look-alike theme, or replacement RAPort UI. Full appearance/functionality parity remains **unachieved**. Earlier add-on smoke runs do not establish original-desktop parity.

## Accepted bounded results

| Run | Source | What passed |
|---|---|---|
| [47852738688](https://github.com/pistislitae/RAPort-OS/actions/runs/47852738688) | 268eec025ca001cd4e722b44538cd0929814cfeb | 44/45 mandatory checks on XRender and XFWM, none missing; Video page was the only failure |
| [47959209996](https://github.com/pistislitae/RAPort-OS/actions/runs/47959209996) | 6f54fb8636baba5ce63690bce1aa584541e04d4a | Original Video page, exact original movie/native decode0. 45contractcovered=10current+35retained per mode, NOT45fresh |
| [47963587831](https://github.com/pistislitae/RAPort-OS/actions/runs/47963587831) | 84cfdee35f423b7542019f966ead76c858a700eb | Original Cortile alive; no-daemon baseline and original bottom-left daemon opening native Fedora Xfdashboard. Older disappearing-Thunar fixture failed geometry checks; not proof of Cortile defects |
| [47965291855](https://github.com/pistislitae/RAPort-OS/actions/runs/47965291855) | 25a97298549c3c16064347adec494bdcbb5d79bf | Two separate native Mousepad processes tile; actual left/right layout geometry changes; exact prior geometry restored; original Cortile alive. 4current+2retained corner checks and9mandatory setup checks |

Original helper ELF hashes preserved, native Fedora dependencies, RPM install/hash/erase/reinstall and preservation of two preexisting native files checked. Latest downloaded encrypted evaluation RPM remains47959209996; test-only updates are not a new installer release.

Earlier bounded passes include six simultaneous original plugins, original global menu action creating native Thunar window, calendar year/event persistence, calculator2+3=5, virtual volume change, launcher/hotcorners, nine safe Settings pages, panel-height xfconf28->29->28 and native dynamic workspaces2->3->2. These do not prove every action of these features.

## GLX visual rejection and active diagnosis

-47962691017workflowgreen45freshfunctional is **not visual acceptance**: Panel screenshot still Home, despite AT-SPI/xfconf actions.
-47964599022 five native GLX configuration variants all rejected: unchanged/stencil/sync-fence/no-frame-pacing/combined. Each Home/Panel pair has identical PNG SHA/RGB0, OCRDeviceInformation. Render vs readback cause not yet localized.
-[47966646086](https://github.com/pistislitae/RAPort-OS/actions/runs/47966646086), source25415fd86f7983f365bc16b2c05be18f1e84bde4: **active, outcome unknown**. Read unchanged original GLX output with GDKroot/GDKoverlay/fresh native XGetImage/shared XWD framebuffer. One consistent source must pass actual Home/Panel OCR and changed pixels. No mixed-source acceptance, no reconstructed scene, reference substitution, XRender substitution or effects removal. Driver/software-renderer diagnosis is not physical GPU proof.

76local unit tests / safety101source files passed at diagnostic source; source-check47966526179success. Later documentation-only commits do not imply runtime retests.

## Evidence boundaries

Fedora45 container userspace/X11/Xvfb/llvmpipe Actions, not a booted physical Fedora Spin or LightDM/PAM/SELinux/hardware session. Public logs/status are accompanied by encrypted authorized-recipient UI evidence; no uncleared screenshots/assets publicly published. Local authenticated gallery contains15actual1920x1080 scenes, lossless RGB verified13.83MiB, each labeled by run/scope. No defective GLX image inserted.

Still incomplete: actual GLX dynamic visual acceptance/effects; Software Center Fedora backend; all media/Add/Apply/Stop/Plymouth/library actions; full dock/autostart/overview/tiling options; theme daemon/weather/accent; video login/PAM/SELinux/physicalhardware; source/redistribution rights. L4ki/Blur-Glassy was not found in inspected original inventories and has been removed, not counted as an original requirement.
