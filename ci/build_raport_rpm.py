#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic RPM v4 / rpm-6 builder & RAPort OS asset generator.

Transforms the base evaluation RPM into the complete rebranded
`raport-os-desktop-1.0.1-1.fc45.x86_64.rpm` package:
- Fixes `usr/local/bin/desert.conf` (`0600` -> `0644`) and installs `raport.conf`
- Generates pure-vector SVG + 4x-supersampled multi-size PNG icons (`16..256`)
  for `raport-logo`, `desert-logo`, `raport-app`, `desert-app`,
  `raport-control-center`, and `desert-control-center` across `RAPort-Dark`,
  `RAPort`, `DESERT-Dark`, `DESERT`, and `hicolor`
- Ships `RAPort-Dark`, `RAPort`, and `RAPort-White` GTK/XFWM4/Icon/Cursor themes
  with high-contrast `#ffffff` panel/systray CSS and unified Docklike + App Grid
  center-dock styling
- Installs `raport-super-key` (XInput2 Windows-key App Grid toggle),
  `desert-session-comand` / `raport-session-command`, resilient `desert-picom`,
  updated `.desktop` entries, `.mo` gettext catalogs (`en`, `en_US`, `id`, +13),
  and `%post`/`%postun` `gtk-update-icon-cache` + `update-desktop-database`
- Declares `Obsoletes: desert-original-evaluation < 5.5.11` and `Provides`
  compatibility so DNF5 cleanly installs on fresh laptops AND upgrades `0.5.0`
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.util
import hashlib
import io
import json
from pathlib import Path
import struct
import time

from PIL import Image, ImageDraw

PACKAGE_NAME = 'raport-os-desktop'
PACKAGE_VERSION = '1.0.1'
PACKAGE_RELEASE = '1.fc45'
PACKAGE_ARCH = 'x86_64'
BUILD_TIMESTAMP = 1796745600

# ---------------------------------------------------------------------------
# Pure-vector SVG + 4x supersampled PNG icon generators
# ---------------------------------------------------------------------------

RAPORT_LOGO_SYMBOLIC_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 64 64">
  <rect x="6" y="6" width="52" height="52" rx="14" ry="14"
        fill="none" stroke="#ffffff" stroke-width="4.5"/>
  <path d="M22 46V18h13.5c6.2 0 10.5 3.7 10.5 9.2 0 4.3-2.5 7.4-6.6 8.6L46.5 46h-6.8l-6.2-9.4H28V46h-6zm6-14.6h6.8c2.9 0 4.8-1.6 4.8-4.1 0-2.5-1.9-4.1-4.8-4.1H28v8.2z"
        fill="#ffffff"/>
  <circle cx="46.5" cy="18.5" r="3.2" fill="#38bdf8"/>
</svg>
"""

RAPORT_LOGO_COLOR_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="raportBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0ea5e9"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#4f46e5"/>
    </linearGradient>
  </defs>
  <rect x="4" y="4" width="56" height="56" rx="15" ry="15" fill="url(#raportBg)"/>
  <rect x="5.2" y="5.2" width="53.6" height="53.6" rx="14" ry="14"
        fill="none" stroke="#ffffff" stroke-opacity="0.28" stroke-width="1.5"/>
  <path d="M20 47V17h14.5c6.8 0 11.5 4 11.5 9.9 0 4.6-2.7 8-7.2 9.3L46.5 47h-7.3l-6.6-10.1H26.5V47H20zm6.5-15.6h7.3c3.2 0 5.2-1.7 5.2-4.4 0-2.7-2-4.4-5.2-4.4h-7.3v8.8z"
        fill="#ffffff"/>
  <circle cx="47.5" cy="17.5" r="3.6" fill="#7dd3fc"/>
</svg>
"""

RAPORT_CONTROL_CENTER_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 32 32">
  <rect x="4.5" y="6.5" width="23" height="8" rx="4" ry="4"
        fill="none" stroke="#ffffff" stroke-width="2.2"/>
  <circle cx="9.8" cy="10.5" r="2.7" fill="#ffffff"/>
  <path d="M8.5 17.5h15a4 4 0 0 1 0 8h-15a4 4 0 0 1 0-8zm13.7 1.3a2.7 2.7 0 1 0 0 5.4 2.7 2.7 0 0 0 0-5.4z"
        fill="#ffffff" fill-rule="evenodd"/>
</svg>
"""

RAPORT_APP_GRID_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="dockTileBg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#263248"/>
      <stop offset="100%" stop-color="#131a29"/>
    </linearGradient>
  </defs>
  <rect x="5" y="5" width="54" height="54" rx="13" ry="13" fill="url(#dockTileBg)"/>
  <rect x="5.75" y="5.75" width="52.5" height="52.5" rx="12.25" ry="12.25"
        fill="none" stroke="#ffffff" stroke-opacity="0.24" stroke-width="1.5"/>
  <rect x="13" y="13" width="10" height="10" rx="3" fill="#38bdf8"/>
  <rect x="27" y="13" width="10" height="10" rx="3" fill="#6366f1"/>
  <rect x="41" y="13" width="10" height="10" rx="3" fill="#a855f7"/>
  <rect x="13" y="27" width="10" height="10" rx="3" fill="#10b981"/>
  <rect x="27" y="27" width="10" height="10" rx="3" fill="#f59e0b"/>
  <rect x="41" y="27" width="10" height="10" rx="3" fill="#ec4899"/>
  <rect x="13" y="41" width="10" height="10" rx="3" fill="#3b82f6"/>
  <rect x="27" y="41" width="10" height="10" rx="3" fill="#14b8a6"/>
  <rect x="41" y="41" width="10" height="10" rx="3" fill="#f43f5e"/>
</svg>
"""


def _png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format='PNG', optimize=True)
    return buf.getvalue()


def render_logo_symbolic_png(size: int) -> bytes:
    scale = 4
    s = size * scale
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = int(round(s * 0.095))
    rad = int(round(s * 0.22))
    sw = max(2, int(round(s * 0.075)))
    d.rounded_rectangle([pad, pad, s - pad - 1, s - pad - 1], radius=rad, outline=(255, 255, 255, 255), width=sw)
    # Crisp geometric 'R' inside squircle
    lx = int(round(s * 0.33))
    top = int(round(s * 0.28))
    bot = int(round(s * 0.72))
    stem = max(2, int(round(s * 0.10)))
    mid_y = int(round(s * 0.51))
    rx = int(round(s * 0.67))
    d.rectangle([lx, top, lx + stem, bot], fill=(255, 255, 255, 255))
    d.rounded_rectangle([lx, top, rx, mid_y], radius=int(round((mid_y - top) * 0.48)), outline=(255, 255, 255, 255), width=stem)
    leg_x0 = int(round(s * 0.47))
    d.polygon(
        [(leg_x0, mid_y - stem // 2), (leg_x0 + stem, mid_y - stem // 2), (rx + stem // 4, bot), (rx - stem + stem // 4, bot)],
        fill=(255, 255, 255, 255),
    )
    dot_r = max(2, int(round(s * 0.05)))
    cx, cy = int(round(s * 0.73)), int(round(s * 0.27))
    d.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=(56, 189, 248, 255))
    return _png_bytes(im.resize((size, size), Image.Resampling.LANCZOS))


def render_logo_color_png(size: int) -> bytes:
    scale = 4
    s = size * scale
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = int(round(s * 0.065))
    rad = int(round(s * 0.235))
    d.rounded_rectangle([pad, pad, s - pad - 1, s - pad - 1], radius=rad, fill=(37, 99, 235, 255), outline=(125, 211, 252, 110), width=max(2, s // 36))
    lx = int(round(s * 0.31))
    top = int(round(s * 0.27))
    bot = int(round(s * 0.73))
    stem = max(2, int(round(s * 0.105)))
    mid_y = int(round(s * 0.51))
    rx = int(round(s * 0.67))
    d.rectangle([lx, top, lx + stem, bot], fill=(255, 255, 255, 255))
    d.rounded_rectangle([lx, top, rx, mid_y], radius=int(round((mid_y - top) * 0.48)), outline=(255, 255, 255, 255), width=stem)
    leg_x0 = int(round(s * 0.46))
    d.polygon(
        [(leg_x0, mid_y - stem // 2), (leg_x0 + stem, mid_y - stem // 2), (rx + stem // 4, bot), (rx - stem + stem // 4, bot)],
        fill=(255, 255, 255, 255),
    )
    dot_r = max(2, int(round(s * 0.055)))
    cx, cy = int(round(s * 0.74)), int(round(s * 0.27))
    d.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=(125, 211, 252, 255))
    return _png_bytes(im.resize((size, size), Image.Resampling.LANCZOS))


def render_control_center_png(size: int) -> bytes:
    scale = 4
    s = size * scale
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sw = max(2, int(round(s * 0.07)))
    x0, x1 = int(round(s * 0.14)), int(round(s * 0.86))
    # Top toggle (outlined, knob left)
    t0, t1 = int(round(s * 0.20)), int(round(s * 0.45))
    tr = (t1 - t0) // 2
    d.rounded_rectangle([x0, t0, x1, t1], radius=tr, outline=(255, 255, 255, 255), width=sw)
    kr = max(2, int(round((t1 - t0) * 0.33)))
    kcx, kcy = x0 + tr, (t0 + t1) // 2
    d.ellipse([kcx - kr, kcy - kr, kcx + kr, kcy + kr], fill=(255, 255, 255, 255))
    # Bottom toggle (filled white, cutout knob right)
    b0, b1 = int(round(s * 0.55)), int(round(s * 0.80))
    br = (b1 - b0) // 2
    d.rounded_rectangle([x0, b0, x1, b1], radius=br, fill=(255, 255, 255, 255))
    kcx2, kcy2 = x1 - br, (b0 + b1) // 2
    d.ellipse([kcx2 - kr, kcy2 - kr, kcx2 + kr, kcy2 + kr], fill=(0, 0, 0, 0))
    return _png_bytes(im.resize((size, size), Image.Resampling.LANCZOS))


def render_app_grid_png(size: int) -> bytes:
    scale = 4
    s = size * scale
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = int(round(s * (5.0 / 64.0)))
    rad = int(round(s * (13.0 / 64.0)))
    d.rounded_rectangle(
        [pad, pad, s - pad - 1, s - pad - 1],
        radius=rad,
        fill=(24, 33, 50, 248),
        outline=(255, 255, 255, 68),
        width=max(2, int(round(s * 0.024))),
    )
    palette = [
        (56, 189, 248, 255), (99, 102, 241, 255), (168, 85, 247, 255),
        (16, 185, 129, 255), (245, 158, 11, 255), (236, 72, 153, 255),
        (59, 130, 246, 255), (20, 184, 166, 255), (244, 63, 94, 255),
    ]
    coords = [13.0, 27.0, 41.0]
    box_w = 10.0
    box_r = int(round(s * (3.0 / 64.0)))
    idx = 0
    for cy in coords:
        for cx in coords:
            x0 = int(round(s * (cx / 64.0)))
            y0 = int(round(s * (cy / 64.0)))
            x1 = int(round(s * ((cx + box_w) / 64.0)))
            y1 = int(round(s * ((cy + box_w) / 64.0)))
            d.rounded_rectangle([x0, y0, x1, y1], radius=box_r, fill=palette[idx])
            idx += 1
    return _png_bytes(im.resize((size, size), Image.Resampling.LANCZOS))


# ---------------------------------------------------------------------------
# Panel / Tray / Dock CSS overlay appended to RAPort & DESERT themes
# ---------------------------------------------------------------------------

RAPORT_PANEL_DOCK_CSS = """
/* === RAPort OS 1.0 Panel, High-Contrast Tray & Unified Dock Polish === */
.xfce4-panel,
.xfce4-panel.background,
.xfce4-panel widget,
.xfce4-panel label,
.xfce4-panel button,
.xfce4-panel button.flat,
.xfce4-panel image,
#sn-button,
#sn-button image,
#systray-10,
#systray-10 box,
#systray-10 button,
#systray-10 image,
#pulseaudio-button,
#pulseaudio-button image,
#xfce4-power-manager-plugin,
#xfce4-power-manager-plugin image,
#indicator-button,
#indicator-button image,
#desert-control-center-13,
#desert-control-center-13 image,
#desert-menu-2,
#desert-menu-2 image {
  color: #ffffff;
  -gtk-icon-style: regular;
}

.panel-time-text,
.panel-date-text,
#desert-datetime-21 label {
  color: #ffffff;
  font-size: 13px;
  font-weight: 600;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.45);
}

#desert-datetime-21 button {
  padding: 0 8px;
  margin: 2px 2px;
  border-radius: 10px;
}

#desert-control-center-13 button {
  padding: 0 6px;
  margin: 2px 2px;
  border-radius: 10px;
}

/* Harmonious Unified Center Dock: Docklike (19) + Divider (24) + App Grid (22) */
#docklike-plugin {
  background-color: transparent;
  border-radius: 30px;
  padding-left: 14px;
  padding-right: 4px;
}

#separator-24 {
  color: rgba(255, 255, 255, 0.22);
  margin-top: 12px;
  margin-bottom: 12px;
}

#desert-app-22,
#desert-app-22 button {
  background-color: transparent;
  border: none;
  border-radius: 20px;
  padding: 2px;
  margin: 1px 10px 1px 2px;
  box-shadow: none;
}

#desert-app-22 button:hover,
#desert-app-22 button:checked {
  background-color: rgba(254, 255, 255, 0.20);
  border-radius: 20px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.25), inset 0 1px 2px rgba(255, 255, 255, 0.22);
}
"""

RAPORT_PICOM_CONF = """#################################
#    RAPort OS Picom Config     #
#################################

backend = "glx";
glx-no-stencil = true;
glx-copy-from-front = false;
glx-no-rebind-pixmap = true;
use-damage = true;
vsync = true;

shadow = false;

fading = true;
fade-in-step = 0.05;
fade-out-step = 0.05;
fade-delta = 8;
no-fading-openclose = false;

inactive-opacity = 1.0;
active-opacity = 1.0;
frame-opacity = 1.0;
inactive-opacity-override = false;

opacity-rule = [
  "100:fullscreen"
];

corner-radius = 22;

corner-radius-rules = [
  "0:class_g = 'Xfce4-panel' && window_type = 'dock' && y = 0",
  "32:class_g = 'Xfce4-panel' && window_type = 'dock' && y > 0"
];

rounded-corners-exclude = [
  "window_type = 'desktop'",
  "window_type = 'tooltip'",
  "window_type = 'dnd'",
  "_GTK_FRAME_EXTENTS@",
  "class_g = 'Xfce4-panel' && window_type = 'dock' && y = 0"
];

blur: {
  method = "dual_kawase";
  strength = 6;
  background = true;
  background-frame = false;
  background-fixed = false;
};

blur-background-exclude = [
  "window_type = 'desktop'",
  "window_type = 'dnd'",
  "_GTK_FRAME_EXTENTS@"
];

animations = (
  {
    triggers = ["open", "show"];
    preset = "appear";
    duration = 0.16;
    scale = 0.92;
  },
  {
    triggers = ["close", "hide"];
    preset = "disappear";
    duration = 0.14;
    scale = 0.92;
  },
  {
    triggers = ["geometry"];
    preset = "geometry-change";
    duration = 0.16;
  }
);

wintypes:
{
  tooltip = { fade = true; shadow = false; opacity = 0.95; focus = true; full-shadow = false; };
  dock = { shadow = false; clip-shadow-above = true; };
  dnd = { shadow = false; };
  popup_menu = { opacity = 0.96; shadow = false; };
  dropdown_menu = { opacity = 0.96; shadow = false; };
};
"""

RAPORT_PICOM_LAUNCHER = """#!/bin/sh
# RAPort OS smart compositor launcher:
# Uses hardware GLX rounded-corners + Dual-Kawase blur on physical GPUs,
# with automatic XRender / XFWM4 compositing fallback on VMs or unsupported drivers.
PICOM_BIN="/usr/local/bin/picom"
[ -x "$PICOM_BIN" ] || PICOM_BIN="$(command -v picom 2>/dev/null || true)"
CONF="/usr/local/bin/raport.conf"
[ -r "$CONF" ] || CONF="/usr/local/bin/desert.conf"

if command -v systemd-detect-virt >/dev/null 2>&1 && systemd-detect-virt -q; then
    killall -q picom 2>/dev/null || true
    xfconf-query -c xfwm4 -p /general/use_compositing -s true 2>/dev/null || true
    exit 0
fi

if [ -n "$PICOM_BIN" ] && [ -r "$CONF" ]; then
    xfconf-query -c xfwm4 -p /general/use_compositing -s false 2>/dev/null || true
    killall -q picom 2>/dev/null || true
    sleep 0.25
    if "$PICOM_BIN" -b --config "$CONF" >/dev/null 2>&1; then
        sleep 0.4
        if pgrep -u "$(id -u)" -x picom >/dev/null 2>&1; then
            exit 0
        fi
    fi
fi

# Fallback: never leave the user without a compositor
xfconf-query -c xfwm4 -p /general/use_compositing -s true 2>/dev/null || true
exit 0
"""

RAPORT_SESSION_COMMAND = """#!/bin/sh
# RAPort OS session power/logout helper invoked by RAPort Menu & Control Center.
ACTION="${1:-logout}"
case "$ACTION" in
  suspend)
    systemctl suspend 2>/dev/null || xfce4-session-logout --suspend 2>/dev/null &
    ;;
  restart|reboot)
    xfce4-session-logout --reboot 2>/dev/null || systemctl reboot 2>/dev/null &
    ;;
  shutdown|poweroff|halt)
    xfce4-session-logout --halt 2>/dev/null || systemctl poweroff 2>/dev/null &
    ;;
  logout)
    xfce4-session-logout --logout 2>/dev/null || xfce4-session-logout 2>/dev/null &
    ;;
  lock)
    xflock4 2>/dev/null || loginctl lock-session 2>/dev/null &
    ;;
  *)
    xfce4-session-logout 2>/dev/null &
    ;;
esac
exit 0
"""

RAPORT_SITECUSTOMIZE = """\"\"\"Process-local Fedora package bridge + RAPort OS UI branding hook.\"\"\"
import os
import subprocess

if os.environ.get('DESERT_FEDORA_SOFTWARE_BACKEND') == '1':
    from fedora_bridge import translate
    _original_popen = subprocess.Popen

    class FedoraPackagePopen(_original_popen):
        def __init__(self, args, *rest, **kw):
            super().__init__(translate(args, shell=kw.get('shell', False)), *rest, **kw)

    subprocess.Popen = FedoraPackagePopen

    if os.environ.get('DESERT_NATIVE_BADGE_DIAGNOSTICS'):
        from native_badge_diagnostics import install
        install()

if os.environ.get('RAPORT_BRAND_UI') == '1':
    def _rebrand_text(val):
        if not isinstance(val, str) or 'DESERT' not in val and 'Desert' not in val:
            return val
        if val in ('DESERT', 'DESERT-Dark', 'DESERT-Dark-Glass', 'DESERT-White'):
            return val
        return (
            val.replace('DESERT OS', 'RAPort OS')
               .replace('DesertOS', 'RAPortOS')
               .replace('DESERT ', 'RAPort ')
               .replace('Desert ', 'RAPort ')
        )

    try:
        import gi
        gi.require_version('Gtk', '3.0')
        from gi.repository import Gtk

        _orig_win_title = Gtk.Window.set_title
        def _raport_win_title(self, title):
            return _orig_win_title(self, _rebrand_text(title))
        Gtk.Window.set_title = _raport_win_title

        _orig_hdr_title = Gtk.HeaderBar.set_title
        def _raport_hdr_title(self, title):
            return _orig_hdr_title(self, _rebrand_text(title))
        Gtk.HeaderBar.set_title = _raport_hdr_title

        _orig_lbl_text = Gtk.Label.set_text
        def _raport_lbl_text(self, text):
            return _orig_lbl_text(self, _rebrand_text(text))
        Gtk.Label.set_text = _raport_lbl_text

        _orig_lbl_markup = Gtk.Label.set_markup
        def _raport_lbl_markup(self, text):
            return _orig_lbl_markup(self, _rebrand_text(text))
        Gtk.Label.set_markup = _raport_lbl_markup
    except Exception:
        pass
"""

RAPORT_SETTINGS_WRAPPER = """#!/bin/sh
unset PYTHONHOME PYTHONPATH PYTHONSTARTUP PYTHONUSERBASE LD_LIBRARY_PATH LD_PRELOAD
export PYTHONHOME=/opt/desert-repository-python/prefix/usr
export PYTHONPATH="/opt/desert-compat/software-native-api:$PYTHONHOME/lib64/python3.14/site-packages:$PYTHONHOME/lib/python3.14/site-packages"
export LD_LIBRARY_PATH="$PYTHONHOME/lib64"
export PYTHONDONTWRITEBYTECODE=1
export RAPORT_BRAND_UI=1
exec /usr/libexec/desert-original-binaries/desert-settings "$@"
"""

RAPORT_SOFTWARE_WRAPPER = """#!/bin/sh
unset PYTHONHOME PYTHONPATH PYTHONSTARTUP PYTHONUSERBASE LD_LIBRARY_PATH LD_PRELOAD
export PYTHONHOME=/opt/desert-repository-python/prefix/usr
export PYTHONPATH="/opt/desert-compat/software-native-api:$PYTHONHOME/lib64/python3.14/site-packages:$PYTHONHOME/lib/python3.14/site-packages"
export LD_LIBRARY_PATH="$PYTHONHOME/lib64"
export PYTHONDONTWRITEBYTECODE=1
export DESERT_NATIVE_RPM_BADGES=1
export DESERT_FEDORA_SOFTWARE_BACKEND=1
export RAPORT_BRAND_UI=1
exec /usr/libexec/desert-original-binaries/desert-software "$@"
"""

POSTIN_SCRIPT = """#!/bin/sh
for d in /usr/share/icons/RAPort-Dark /usr/share/icons/RAPort /usr/share/icons/RAPort-White \
         /usr/share/icons/DESERT-Dark /usr/share/icons/DESERT /usr/share/icons/DESERT-Dark-Glass \
         /usr/share/icons/hicolor; do
    if [ -d "$d" ] && command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -q -f -t "$d" >/dev/null 2>&1 || true
    fi
done
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications >/dev/null 2>&1 || true
fi
if [ ! -e /etc/lsb-release ]; then
    cat > /etc/lsb-release <<'EOF'
DISTRIB_ID="RAPort OS"
DISTRIB_RELEASE="1.0"
DISTRIB_CODENAME="fedora45"
DISTRIB_DESCRIPTION="RAPort OS 1.0 (Fedora 45 XFCE)"
EOF
    chmod 0644 /etc/lsb-release || true
fi
exit 0
"""

POSTUN_SCRIPT = """#!/bin/sh
for d in /usr/share/icons/RAPort-Dark /usr/share/icons/RAPort /usr/share/icons/DESERT-Dark /usr/share/icons/DESERT /usr/share/icons/hicolor; do
    if [ -d "$d" ] && command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -q -f -t "$d" >/dev/null 2>&1 || true
    fi
done
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications >/dev/null 2>&1 || true
fi
exit 0
"""

# ---------------------------------------------------------------------------
# GNU gettext .mo binary reader & writer
# ---------------------------------------------------------------------------

def parse_mo(data: bytes) -> dict[str, str]:
    if len(data) < 28:
        return {}
    magic = struct.unpack_from('<I', data, 0)[0]
    endian = '<' if magic == 0x950412DE else ('>' if magic == 0xDE120495 else None)
    if endian is None:
        return {}
    _, nstrings, orig_off, trans_off = struct.unpack_from(endian + 'IIII', data, 4)
    catalog = {}
    for i in range(nstrings):
        olen, ooff = struct.unpack_from(endian + 'II', data, orig_off + i * 8)
        tlen, toff = struct.unpack_from(endian + 'II', data, trans_off + i * 8)
        msgid = data[ooff:ooff + olen].decode('utf-8', 'replace')
        msgstr = data[toff:toff + tlen].decode('utf-8', 'replace')
        catalog[msgid] = msgstr
    return catalog


def build_mo(catalog: dict[str, str]) -> bytes:
    keys = sorted(catalog.keys())
    n = len(keys)
    orig_tab_off = 28
    trans_tab_off = orig_tab_off + n * 8
    pool_off = trans_tab_off + n * 8
    orig_tab = bytearray()
    trans_tab = bytearray()
    pool = bytearray()

    for k in keys:
        kb = k.encode('utf-8')
        orig_tab += struct.pack('<II', len(kb), pool_off + len(pool))
        pool += kb + b'\x00'
    for k in keys:
        vb = catalog[k].encode('utf-8')
        trans_tab += struct.pack('<II', len(vb), pool_off + len(pool))
        pool += vb + b'\x00'

    header = struct.pack('<7I', 0x950412DE, 0, n, orig_tab_off, trans_tab_off, 0, 0)
    return bytes(header + orig_tab + trans_tab + pool)


def rebrand_catalog_text(text: str) -> str:
    return (
        text.replace('DESERT OS', 'RAPort OS')
            .replace('DesertOS', 'RAPortOS')
            .replace('DESERT', 'RAPort')
            .replace('Desert', 'RAPort')
    )


EN_ID_CATALOGS = {
    'desert-app.mo': {
        'en': {
            'DESERT App': 'RAPort App Launcher',
            'RAPort App': 'RAPort App Launcher',
            'Search applications...': 'Search applications...',
        },
        'id': {
            'DESERT App': 'Peluncur Aplikasi RAPort',
            'RAPort App': 'Peluncur Aplikasi RAPort',
            'Search applications...': 'Cari aplikasi...',
        },
    },
    'desert-menu.mo': {
        'en': {
            'DESERT About': 'About RAPort OS',
            'RAPort About': 'About RAPort OS',
            'DESERT Menu': 'RAPort Menu',
            'RAPort Menu': 'RAPort Menu',
            'About This Computer': 'About This Computer',
            'System Settings...': 'RAPort Settings...',
            'App Store...': 'RAPort Software...',
        },
        'id': {
            'DESERT About': 'Tentang RAPort OS',
            'RAPort About': 'Tentang RAPort OS',
            'DESERT Menu': 'Menu RAPort',
            'RAPort Menu': 'Menu RAPort',
            'About This Computer': 'Tentang Komputer Ini',
            'System Settings...': 'Pengaturan RAPort...',
            'App Store...': 'Pusat Aplikasi RAPort...',
            'Recent Items': 'Berkas Terbaru',
            'Force Quit...': 'Tutup Paksa...',
            'Sleep': 'Tidur',
            'Restart...': 'Mulai Ulang...',
            'Shut Down...': 'Matikan...',
            'Log Out...': 'Keluar Sesi...',
        },
    },
    'desert-control-center.mo': {
        'en': {'Control Center': 'RAPort Control Center'},
        'id': {'Control Center': 'Pusat Kontrol RAPort'},
    },
    'desert-weather.mo': {
        'en': {'DESERT Weather': 'RAPort Weather', 'RAPort Weather': 'RAPort Weather'},
        'id': {'DESERT Weather': 'Cuaca RAPort', 'RAPort Weather': 'Cuaca RAPort'},
    },
    'desert-calendar.mo': {
        'en': {'DESERT Calendar': 'RAPort Calendar', 'RAPort Calendar': 'RAPort Calendar'},
        'id': {'DESERT Calendar': 'Kalender RAPort', 'RAPort Calendar': 'Kalender RAPort'},
    },
    'desert-calculator.mo': {
        'en': {'DESERT Calculator': 'RAPort Calculator', 'RAPort Calculator': 'RAPort Calculator'},
        'id': {'DESERT Calculator': 'Kalkulator RAPort', 'RAPort Calculator': 'Kalkulator RAPort'},
    },
    'desert-settings.mo': {
        'en': {'DESERT Settings': 'RAPort Settings'},
        'id': {'DESERT Settings': 'Pengaturan RAPort'},
    },
    'desert-software.mo': {
        'en': {'DESERT Software': 'RAPort Software'},
        'id': {'DESERT Software': 'Pusat Aplikasi RAPort'},
    },
}


# ---------------------------------------------------------------------------
# Zstandard Ctypes Compressor / Decompressor
# ---------------------------------------------------------------------------

def _load_zstd():
    lib = ctypes.CDLL(ctypes.util.find_library('zstd') or 'libzstd.so.1')
    return lib


def zstd_decompress(payload: bytes) -> bytes:
    lib = _load_zstd()

    class ZSTD_inBuffer(ctypes.Structure):
        _fields_ = [('src', ctypes.c_void_p), ('size', ctypes.c_size_t), ('pos', ctypes.c_size_t)]

    class ZSTD_outBuffer(ctypes.Structure):
        _fields_ = [('dst', ctypes.c_void_p), ('size', ctypes.c_size_t), ('pos', ctypes.c_size_t)]

    lib.ZSTD_createDStream.restype = ctypes.c_void_p
    lib.ZSTD_initDStream.argtypes = [ctypes.c_void_p]
    lib.ZSTD_decompressStream.argtypes = [ctypes.c_void_p, ctypes.POINTER(ZSTD_outBuffer), ctypes.POINTER(ZSTD_inBuffer)]
    lib.ZSTD_decompressStream.restype = ctypes.c_size_t
    lib.ZSTD_freeDStream.argtypes = [ctypes.c_void_p]

    src_buf = ctypes.create_string_buffer(payload, len(payload))
    in_b = ZSTD_inBuffer(ctypes.cast(src_buf, ctypes.c_void_p), len(payload), 0)
    chunk = ctypes.create_string_buffer(4 * 1024 * 1024)
    dctx = lib.ZSTD_createDStream()
    lib.ZSTD_initDStream(dctx)
    out = []
    try:
        while in_b.pos < in_b.size:
            out_b = ZSTD_outBuffer(ctypes.cast(chunk, ctypes.c_void_p), len(chunk), 0)
            lib.ZSTD_decompressStream(dctx, ctypes.byref(out_b), ctypes.byref(in_b))
            if out_b.pos:
                out.append(chunk.raw[:out_b.pos])
            else:
                break
    finally:
        lib.ZSTD_freeDStream(dctx)
    return b''.join(out)


def zstd_compress(data: bytes, level: int = 9) -> bytes:
    lib = _load_zstd()
    lib.ZSTD_compressBound.argtypes = [ctypes.c_size_t]
    lib.ZSTD_compressBound.restype = ctypes.c_size_t
    lib.ZSTD_compress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    lib.ZSTD_compress.restype = ctypes.c_size_t
    lib.ZSTD_isError.argtypes = [ctypes.c_size_t]
    lib.ZSTD_isError.restype = ctypes.c_uint

    bound = lib.ZSTD_compressBound(len(data))
    dst = ctypes.create_string_buffer(bound)
    src = ctypes.create_string_buffer(data, len(data))
    written = lib.ZSTD_compress(dst, bound, src, len(data), level)
    if lib.ZSTD_isError(written):
        raise RuntimeError(f'ZSTD_compress failed: code={written}')
    return dst.raw[:written]


# ---------------------------------------------------------------------------
# RPM Header + newc CPIO Reader & Writer
# ---------------------------------------------------------------------------

def parse_rpm_header(buf: bytes, pos: int):
    magic, nindex, hsize = struct.unpack_from('!8sII', buf, pos)
    if magic != b'\x8e\xad\xe8\x01\x00\x00\x00\x00':
        raise ValueError('Invalid RPM header magic')
    idx_off = pos + 16
    store_off = idx_off + nindex * 16
    store = buf[store_off:store_off + hsize]
    tags = {}
    for i in range(nindex):
        tag, typ, off, cnt = struct.unpack_from('!IIII', buf, idx_off + i * 16)
        tags[tag] = (typ, off, cnt)
    return tags, store, store_off + hsize


def decode_tag(tags, store: bytes, tag: int):
    if tag not in tags:
        return None
    typ, off, cnt = tags[tag]
    if typ == 6:
        return store[off:store.index(b'\x00', off)].decode('utf-8', 'replace')
    if typ in (8, 9):
        out, cur = [], off
        for _ in range(cnt):
            end = store.index(b'\x00', cur)
            out.append(store[cur:end].decode('utf-8', 'replace'))
            cur = end + 1
        return out
    if typ == 4:
        return list(struct.unpack_from(f'!{cnt}I', store, off))
    if typ == 3:
        return list(struct.unpack_from(f'!{cnt}H', store, off))
    if typ == 7:
        return store[off:off + cnt]
    raise ValueError(f'Unsupported RPM tag type: {typ}')


def unpack_cpio(cpio: bytes) -> list[dict]:
    entries = []
    cur = 0
    while cur + 110 <= len(cpio):
        if cpio[cur:cur + 6] not in (b'070701', b'070702'):
            raise ValueError(f'Unexpected CPIO magic at {cur}')
        mode = int(cpio[cur + 14:cur + 22], 16)
        mtime = int(cpio[cur + 46:cur + 54], 16)
        filesize = int(cpio[cur + 54:cur + 62], 16)
        namesize = int(cpio[cur + 94:cur + 102], 16)
        name_start = cur + 110
        name = cpio[name_start:name_start + namesize - 1].decode('utf-8', 'surrogateescape')
        data_start = (name_start + namesize + 3) & ~3
        data_end = data_start + filesize
        cur = (data_end + 3) & ~3
        if name == 'TRAILER!!!':
            break
        rel = name.lstrip('./')
        body = cpio[data_start:data_end]
        entries.append({'path': rel, 'mode': mode, 'mtime': mtime, 'data': body})
    return entries


def iter_cpio_chunks(entries: list[dict]):
    offset = 0
    for idx, row in enumerate(entries, start=1):
        name_bytes = ('./' + row['path']).encode('utf-8', 'surrogateescape') + b'\x00'
        mode = row['mode']
        is_dir = (mode & 0o170000) == 0o040000
        body = b'' if is_dir else row['data']
        nlink = 2 if is_dir else 1
        hdr = (
            f'070701'
            f'{idx:08x}'
            f'{mode:08x}'
            f'{0:08x}'
            f'{0:08x}'
            f'{nlink:08x}'
            f'{row["mtime"]:08x}'
            f'{len(body):08x}'
            f'{0:08x}'
            f'{1:08x}'
            f'{0:08x}'
            f'{0:08x}'
            f'{len(name_bytes):08x}'
            f'{0:08x}'
        ).encode('ascii')
        chunk = hdr + name_bytes
        offset += len(chunk)
        if offset % 4:
            pad = 4 - (offset % 4)
            chunk += b'\x00' * pad
            offset += pad
        yield chunk
        if body:
            offset += len(body)
            yield body
            if offset % 4:
                pad = 4 - (offset % 4)
                offset += pad
                yield b'\x00' * pad

    trailer_name = b'TRAILER!!!\x00'
    trailer_hdr = (
        f'070701{0:08x}{0:08x}{0:08x}{0:08x}{1:08x}{0:08x}{0:08x}'
        f'{0:08x}{0:08x}{0:08x}{0:08x}{len(trailer_name):08x}{0:08x}'
    ).encode('ascii')
    tail = trailer_hdr + trailer_name
    offset += len(tail)
    if offset % 4:
        tail += b'\x00' * (4 - (offset % 4))
    yield tail


def stream_zstd_cpio(entries: list[dict], level: int = 6) -> tuple[bytes, int, str, str]:
    """Stream CPIO entries through ZSTD_CStream with low memory footprint."""
    lib = _load_zstd()

    class ZSTD_inBuffer(ctypes.Structure):
        _fields_ = [('src', ctypes.c_void_p), ('size', ctypes.c_size_t), ('pos', ctypes.c_size_t)]

    class ZSTD_outBuffer(ctypes.Structure):
        _fields_ = [('dst', ctypes.c_void_p), ('size', ctypes.c_size_t), ('pos', ctypes.c_size_t)]

    lib.ZSTD_createCStream.restype = ctypes.c_void_p
    lib.ZSTD_initCStream.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.ZSTD_initCStream.restype = ctypes.c_size_t
    lib.ZSTD_compressStream.argtypes = [ctypes.c_void_p, ctypes.POINTER(ZSTD_outBuffer), ctypes.POINTER(ZSTD_inBuffer)]
    lib.ZSTD_compressStream.restype = ctypes.c_size_t
    lib.ZSTD_endStream.argtypes = [ctypes.c_void_p, ctypes.POINTER(ZSTD_outBuffer)]
    lib.ZSTD_endStream.restype = ctypes.c_size_t
    lib.ZSTD_freeCStream.argtypes = [ctypes.c_void_p]
    lib.ZSTD_isError.argtypes = [ctypes.c_size_t]
    lib.ZSTD_isError.restype = ctypes.c_uint

    cctx = lib.ZSTD_createCStream()
    lib.ZSTD_initCStream(cctx, level)
    out_chunk = ctypes.create_string_buffer(2 * 1024 * 1024)
    comp_parts: list[bytes] = []
    cpio_sha = hashlib.sha256()
    comp_sha = hashlib.sha256()
    cpio_len = 0

    buf = bytearray()
    try:
        def flush_buf():
            if not buf:
                return
            raw_b = bytes(buf)
            buf.clear()
            src = ctypes.create_string_buffer(raw_b, len(raw_b))
            in_b = ZSTD_inBuffer(ctypes.cast(src, ctypes.c_void_p), len(raw_b), 0)
            while in_b.pos < in_b.size:
                out_b = ZSTD_outBuffer(ctypes.cast(out_chunk, ctypes.c_void_p), len(out_chunk), 0)
                rc = lib.ZSTD_compressStream(cctx, ctypes.byref(out_b), ctypes.byref(in_b))
                if lib.ZSTD_isError(rc):
                    raise RuntimeError(f'ZSTD_compressStream failed: {rc}')
                if out_b.pos:
                    piece = out_chunk.raw[:out_b.pos]
                    comp_sha.update(piece)
                    comp_parts.append(piece)

        for chunk in iter_cpio_chunks(entries):
            cpio_len += len(chunk)
            cpio_sha.update(chunk)
            buf.extend(chunk)
            if len(buf) >= 2 * 1024 * 1024:
                flush_buf()
        flush_buf()

        while True:
            out_b = ZSTD_outBuffer(ctypes.cast(out_chunk, ctypes.c_void_p), len(out_chunk), 0)
            rem = lib.ZSTD_endStream(cctx, ctypes.byref(out_b))
            if lib.ZSTD_isError(rem):
                raise RuntimeError(f'ZSTD_endStream failed: {rem}')
            if out_b.pos:
                piece = out_chunk.raw[:out_b.pos]
                comp_sha.update(piece)
                comp_parts.append(piece)
            if rem == 0:
                break
    finally:
        lib.ZSTD_freeCStream(cctx)

    return b''.join(comp_parts), cpio_len, cpio_sha.hexdigest(), comp_sha.hexdigest()


def build_rpm_header(region_tag: int, tag_values: list[tuple[int, int, object]]) -> bytes:
    """Build an RPM v4 header with an immutable region tag (`62` or `63`)."""
    sorted_tags = sorted(tag_values, key=lambda x: x[0])
    total_nindex = len(sorted_tags) + 1
    store = bytearray()
    index_rows = []

    for tag, typ, val in sorted_tags:
        if typ == 3:  # INT16
            if len(store) % 2:
                store += b'\x00'
            off = len(store)
            cnt = len(val)
            store += struct.pack(f'!{cnt}H', *val)
        elif typ == 4:  # INT32
            if len(store) % 4:
                store += b'\x00' * (4 - (len(store) % 4))
            off = len(store)
            cnt = len(val)
            store += struct.pack(f'!{cnt}I', *val)
        elif typ == 6:  # STRING
            off = len(store)
            cnt = 1
            store += val.encode('utf-8') + b'\x00'
        elif typ == 7:  # BIN
            off = len(store)
            cnt = len(val)
            store += bytes(val)
        elif typ in (8, 9):  # STRING_ARRAY / I18NSTRING
            off = len(store)
            cnt = len(val)
            for item in val:
                store += item.encode('utf-8', 'surrogateescape') + b'\x00'
        else:
            raise ValueError(f'Unsupported RPM header type {typ}')
        index_rows.append((tag, typ, off, cnt))

    region_off = len(store)
    store += struct.pack('!IIiI', region_tag, 7, -(total_nindex * 16), 16)
    all_index = [(region_tag, 7, region_off, 16), *index_rows]

    hdr = bytearray()
    hdr += struct.pack('!8sII', b'\x8e\xad\xe8\x01\x00\x00\x00\x00', len(all_index), len(store))
    for tag, typ, off, cnt in all_index:
        hdr += struct.pack('!IIII', tag, typ, off, cnt)
    hdr += store
    return bytes(hdr)


def assemble_rpm(
    *,
    pkg_name: str,
    pkg_version: str,
    pkg_release: str,
    summary: str,
    description: str,
    license_name: str,
    entries: list[dict],
    require_flags: list[int],
    require_names: list[str],
    require_versions: list[str],
    provide_flags: list[int],
    provide_names: list[str],
    provide_versions: list[str],
    obsolete_flags: list[int] | None = None,
    obsolete_names: list[str] | None = None,
    obsolete_versions: list[str] | None = None,
    postin_script: str | None = None,
    postun_script: str | None = None,
    zstd_level: int = 6,
) -> bytes:
    entries = sorted(entries, key=lambda r: '/' + r['path'])
    comp_bytes, cpio_len, cpio_sha_hex, comp_sha_hex = stream_zstd_cpio(entries, level=zstd_level)

    dir_map: dict[str, int] = {}
    dirnames: list[str] = []
    dirindexes: list[int] = []
    basenames: list[str] = []
    filesizes: list[int] = []
    filemodes: list[int] = []
    filerdevs: list[int] = []
    filemtimes: list[int] = []
    filedigests: list[str] = []
    filelinktos: list[str] = []
    fileflags: list[int] = []
    fileusernames: list[str] = []
    filegroupnames: list[str] = []
    fileverifyflags: list[int] = []
    filedevices: list[int] = []
    fileinodes: list[int] = []
    filelangs: list[str] = []
    filecolors: list[int] = []

    total_installed_size = 0

    for idx, row in enumerate(entries, start=1):
        full = '/' + row['path']
        slash = full.rfind('/')
        dname = full[:slash + 1]
        bname = full[slash + 1:]
        if dname not in dir_map:
            dir_map[dname] = len(dirnames)
            dirnames.append(dname)
        dirindexes.append(dir_map[dname])
        basenames.append(bname)

        mode = row['mode']
        ftype = mode & 0o170000
        body = row['data']
        if ftype == 0o040000:  # dir
            filesizes.append(4096)
            filedigests.append('')
            filelinktos.append('')
            filecolors.append(0)
        elif ftype == 0o120000:  # symlink
            target = body.decode('utf-8', 'surrogateescape')
            filesizes.append(len(body))
            total_installed_size += len(body)
            filedigests.append('')
            filelinktos.append(target)
            filecolors.append(0)
        else:  # regular file
            filesizes.append(len(body))
            total_installed_size += len(body)
            filedigests.append(hashlib.sha256(body).hexdigest())
            filelinktos.append('')
            is_elf64 = len(body) >= 16 and body[:5] == b'\x7fELF\x02'
            filecolors.append(2 if is_elf64 else 0)

        filemodes.append(mode & 0xFFFF)
        filerdevs.append(0)
        filemtimes.append(row['mtime'])
        fileflags.append(0)
        fileusernames.append('root')
        filegroupnames.append('root')
        fileverifyflags.append(0xFFFFFFFF)
        filedevices.append(1)
        fileinodes.append(idx)
        filelangs.append('')

    main_tags: list[tuple[int, int, object]] = [
        (100, 8, ['C']),
        (1000, 6, pkg_name),
        (1001, 6, pkg_version),
        (1002, 6, pkg_release),
        (1004, 9, [summary]),
        (1005, 9, [description]),
        (1006, 4, [BUILD_TIMESTAMP]),
        (1007, 6, 'raport-build.local'),
        (1009, 4, [min(total_installed_size, 0xFFFFFFFF)]),
        (1014, 6, license_name),
        (1016, 9, ['User Interface/Desktops']),
        (1020, 6, 'https://github.com/pistislitae/RAPort-OS'),
        (1021, 6, 'linux'),
        (1022, 6, PACKAGE_ARCH),
        (1028, 4, filesizes),
        (1030, 3, filemodes),
        (1033, 3, filerdevs),
        (1034, 4, filemtimes),
        (1035, 8, filedigests),
        (1036, 8, filelinktos),
        (1037, 4, fileflags),
        (1039, 8, fileusernames),
        (1040, 8, filegroupnames),
        (1044, 6, f'{pkg_name}-{pkg_version}-{pkg_release}.src.rpm'),
        (1045, 4, fileverifyflags),
        (1047, 8, provide_names),
        (1048, 4, require_flags),
        (1049, 8, require_names),
        (1050, 8, require_versions),
        (1064, 6, '6.1.0'),
        (1095, 4, filedevices),
        (1096, 4, fileinodes),
        (1097, 8, filelangs),
        (1112, 4, provide_flags),
        (1113, 8, provide_versions),
        (1116, 4, dirindexes),
        (1117, 8, basenames),
        (1118, 8, dirnames),
        (1124, 6, 'cpio'),
        (1125, 6, 'zstd'),
        (1126, 6, str(zstd_level)),
        (1132, 6, 'x86_64-redhat-linux-gnu'),
        (1140, 4, filecolors),
        (5011, 4, [8]),
        (5062, 6, 'utf-8'),
        (5092, 8, [comp_sha_hex]),
        (5093, 4, [8]),
        (5097, 8, [cpio_sha_hex]),
    ]

    if postin_script:
        main_tags.append((1024, 6, postin_script))
        main_tags.append((1086, 8, ['/usr/bin/sh']))
    if postun_script:
        main_tags.append((1026, 6, postun_script))
        main_tags.append((1088, 8, ['/usr/bin/sh']))
    if obsolete_names:
        main_tags.append((1090, 8, obsolete_names))
        main_tags.append((1114, 4, obsolete_flags or [0] * len(obsolete_names)))
        main_tags.append((1115, 8, obsolete_versions or [''] * len(obsolete_names)))

    main_hdr = build_rpm_header(63, main_tags)
    md5_h = hashlib.md5()
    md5_h.update(main_hdr)
    md5_h.update(comp_bytes)

    sig_tags: list[tuple[int, int, object]] = [
        (269, 6, hashlib.sha1(main_hdr).hexdigest()),
        (273, 6, hashlib.sha256(main_hdr).hexdigest()),
        (1000, 4, [len(main_hdr) + len(comp_bytes)]),
        (1004, 7, md5_h.digest()),
        (1007, 4, [cpio_len]),
    ]
    sig_hdr = build_rpm_header(62, sig_tags)
    if len(sig_hdr) % 8:
        sig_hdr += b'\x00' * (8 - (len(sig_hdr) % 8))

    nevra_lead = f'{pkg_name}-{pkg_version}-{pkg_release}'.encode('ascii')[:65].ljust(66, b'\x00')
    lead = struct.pack('!4sBBhh66shh16s', b'\xed\xab\xee\xdb', 3, 0, 0, 1, nevra_lead, 1, 5, b'\x00' * 16)
    return lead + sig_hdr + main_hdr + comp_bytes


# ---------------------------------------------------------------------------
# RAPort OS Asset & File Tree Transformation
# ---------------------------------------------------------------------------

DESKTOP_ENTRIES = {
    'usr/share/applications/desert-settings.desktop': """[Desktop Entry]
Name=RAPort Settings
Name[id]=Pengaturan RAPort
Comment=Configure RAPort OS themes, panels, hot corners, fonts, and desktop behavior
Comment[id]=Atur tema, panel, sudut aktif, font, dan perilaku desktop RAPort OS
Exec=/usr/local/bin/desert-settings
Icon=desert-settings
Terminal=false
Type=Application
Categories=Settings;DesktopSettings;X-XFCE-SettingsDialog;
StartupNotify=true
StartupWMClass=desert-settings
""",
    'usr/share/applications/desert-software.desktop': """[Desktop Entry]
Name=RAPort Software
Name[id]=Pusat Aplikasi RAPort
Comment=Browse and manage Fedora RPM & Flatpak applications on RAPort OS
Comment[id]=Jelajahi dan kelola aplikasi Fedora RPM & Flatpak di RAPort OS
Exec=/usr/local/bin/desert-software
Icon=desert-software
Terminal=false
Type=Application
Categories=System;PackageManager;GTK;
StartupNotify=true
StartupWMClass=desert-software
""",
    'usr/share/applications/desert-calendar.desktop': """[Desktop Entry]
Name=RAPort Calendar
Name[id]=Kalender RAPort
Comment=Manage schedule, events, and reminders on RAPort OS
Comment[id]=Kelola jadwal, agenda, dan pengingat di RAPort OS
Exec=/usr/local/bin/desert-calendar
Icon=desert-calendar
Terminal=false
Type=Application
Categories=Office;Calendar;GTK;
StartupNotify=true
StartupWMClass=desert-calendar
""",
    'usr/share/applications/desert-calculator.desktop': """[Desktop Entry]
Name=RAPort Calculator
Name[id]=Kalkulator RAPort
Comment=Perform arithmetic and scientific calculations
Comment[id]=Kalkulator cepat RAPort OS
Exec=/usr/local/bin/desert-calculator
Icon=desert-calculator
Terminal=false
Type=Application
Categories=Utility;Calculator;GTK;
StartupNotify=true
StartupWMClass=desert-calculator
""",
    'usr/share/applications/desert-power-tools.desktop': """[Desktop Entry]
Name=RAPort Power Tools
Name[id]=RAPort Power Tools
Comment=Curated Fedora feature & application launcher for RAPort OS
Comment[id]=Katalog fitur & peluncur aplikasi pilihan RAPort OS
Exec=/usr/local/bin/desert-power-tools
Icon=desert-power-tools
Terminal=false
Type=Application
Categories=System;Settings;GTK;
StartupNotify=true
""",
    'usr/share/applications/desert-timezone.desktop': """[Desktop Entry]
Name=RAPort Timezone
Name[id]=Zona Waktu RAPort
Comment=Configure system timezone
Comment[id]=Atur zona waktu sistem
Exec=/usr/local/bin/desert-timezone
Icon=preferences-system-time
Terminal=false
Type=Application
Categories=Settings;System;
StartupNotify=true
""",
    'usr/share/applications/desert-keyboard-layout.desktop': """[Desktop Entry]
Name=RAPort Keyboard Layout
Name[id]=Tata Letak Papan Ketik RAPort
Comment=Configure keyboard layouts and shortcuts
Comment[id]=Atur tata letak papan ketik
Exec=/usr/local/bin/desert-keyboard-layout
Icon=input-keyboard
Terminal=false
Type=Application
Categories=Settings;HardwareSettings;
StartupNotify=true
""",
}

SAFE_ELF_DISPLAY_REPLACEMENTS = {
    'usr/lib64/xfce4/panel/plugins/libdesertmenu.so': [
        (b'2026 DESERT OS Linux', b'2026 RAPort OS Linux'),
        (b'DESERT About\x00', b'RAPort About\x00'),
        (b'DESERT Menu\x00', b'RAPort Menu\x00'),
    ],
    'usr/lib64/xfce4/panel/plugins/libdesertapp.so': [
        (b'DESERT App\x00', b'RAPort App\x00'),
    ],
    'usr/lib64/xfce4/panel/plugins/libdesertweather.so': [
        (b'DESERT Weather\x00', b'RAPort Weather\x00'),
    ],
    'usr/local/bin/desert-calendar': [
        (b'DESERT OS', b'RAPort OS'),
        (b'DESERT Calendar', b'RAPort Calendar'),
    ],
    'usr/local/bin/desert-calculator': [
        (b'DESERT OS', b'RAPort OS'),
        (b'DESERT Calculator', b'RAPort Calculator'),
    ],
    'usr/local/bin/desert-calendar-notifications': [
        (b'DESERT Calendar', b'RAPort Calendar'),
    ],
}


def build_raport_icon_entries(mtime: int) -> dict[str, tuple[int, bytes]]:
    """Return all RAPort-Dark, RAPort, RAPort-White, DESERT*, and hicolor icon files."""
    files: dict[str, tuple[int, bytes]] = {}
    reg = 0o100644
    dir_m = 0o040755

    def add_dir(path: str):
        parts = path.strip('/').split('/')
        for i in range(2, len(parts) + 1):
            sub = '/'.join(parts[:i])
            files.setdefault(sub, (dir_m, b''))

    def add_file(path: str, data: bytes, mode: int = reg):
        parent = path.rsplit('/', 1)[0]
        if '/' in parent:
            add_dir(parent)
        files[path] = (mode, data)

    logo_sym_svg = RAPORT_LOGO_SYMBOLIC_SVG.encode('utf-8')
    logo_col_svg = RAPORT_LOGO_COLOR_SVG.encode('utf-8')
    cc_svg = RAPORT_CONTROL_CENTER_SVG.encode('utf-8')
    app_svg = RAPORT_APP_GRID_SVG.encode('utf-8')

    sizes_small = [16, 22, 24, 32, 48]
    sizes_all = [16, 22, 24, 32, 48, 64, 96, 128, 256]

    logo_sym_pngs = {s: render_logo_symbolic_png(s) for s in sizes_all}
    logo_col_pngs = {s: render_logo_color_png(s) for s in sizes_all}
    cc_pngs = {s: render_control_center_png(s) for s in sizes_small + [64]}
    app_pngs = {s: render_app_grid_png(s) for s in sizes_all}

    # Build RAPort-Dark & RAPort index.theme inheriting DESERT-Dark / DESERT + Adwaita + hicolor
    raport_dark_dirs = []
    for s in sizes_all:
        raport_dark_dirs.append(f'apps/{s}')
    raport_dark_dirs += ['apps/scalable', 'apps/symbolic']
    for s in sizes_small:
        raport_dark_dirs.append(f'status/{s}')
        raport_dark_dirs.append(f'panel/{s}')
    raport_dark_dirs += ['status/scalable', 'places/scalable']

    sections = []
    for d in raport_dark_dirs:
        parts = d.split('/')
        cat = {'apps': 'Applications', 'status': 'Status', 'panel': 'Status', 'places': 'Places'}[parts[0]]
        if parts[1] in ('scalable', 'symbolic'):
            sections.append(f'[{d}]\nContext={cat}\nSize=64\nMinSize=16\nMaxSize=512\nType=Scalable\n')
        else:
            sz = int(parts[1])
            sections.append(f'[{d}]\nContext={cat}\nSize={sz}\nType=Fixed\n')

    raport_dark_index = (
        '[Icon Theme]\n'
        'Name=RAPort-Dark\n'
        'Comment=RAPort OS Official Dark Icon Theme\n'
        'Inherits=RAPort,DESERT-Dark,DESERT,Adwaita,hicolor\n'
        'Example=folder\n'
        'Directories=' + ','.join(raport_dark_dirs) + '\n\n' +
        '\n'.join(sections)
    ).encode('utf-8')

    raport_light_index = (
        '[Icon Theme]\n'
        'Name=RAPort\n'
        'Comment=RAPort OS Official Icon Theme\n'
        'Inherits=DESERT,Adwaita,hicolor\n'
        'Example=folder\n'
        'Directories=' + ','.join(raport_dark_dirs) + '\n\n' +
        '\n'.join(sections)
    ).encode('utf-8')

    add_file('usr/share/icons/RAPort-Dark/index.theme', raport_dark_index)
    add_file('usr/share/icons/RAPort/index.theme', raport_light_index)

    # Cursor theme RAPort-White inheriting DESERT-White
    add_file(
        'usr/share/icons/RAPort-White/index.theme',
        b'[Icon Theme]\nName=RAPort-White\nComment=RAPort OS Cursor Theme\nInherits=DESERT-White\n',
    )
    add_dir('usr/share/icons/RAPort-White')
    files['usr/share/icons/RAPort-White/cursors'] = (0o120777, b'../DESERT-White/cursors')

    # Populate icons in RAPort-Dark & RAPort
    for theme_name in ('RAPort-Dark', 'RAPort'):
        base = f'usr/share/icons/{theme_name}'
        # Panel / symbolic brand logos (white crisp emblem on dark panel!)
        for stem in ('raport-logo', 'desert-logo', 'org.xfce.panel.applicationsmenu', 'xfce4-panel-menu'):
            add_file(f'{base}/apps/symbolic/{stem}.svg', logo_sym_svg)
            add_file(f'{base}/apps/scalable/{stem}.svg', logo_sym_svg if stem in ('raport-logo', 'desert-logo') else logo_col_svg)
            for s in sizes_all:
                add_file(f'{base}/apps/{s}/{stem}.png', logo_sym_pngs[s])
            for s in sizes_small:
                add_file(f'{base}/panel/{s}/{stem}.png', logo_sym_pngs[s])
                add_file(f'{base}/status/{s}/{stem}.png', logo_sym_pngs[s])

        # Color OS distributor emblem
        for stem in ('raport-os', 'distributor-logo', 'fedora-logo-icon'):
            add_file(f'{base}/places/scalable/{stem}.svg', logo_col_svg)
            add_file(f'{base}/apps/scalable/{stem}.svg', logo_col_svg)

        # Control Center icons (crisp #ffffff dual-toggle at all sizes)
        for stem in ('desert-control-center', 'raport-control-center', 'desert-control-center-plugins'):
            add_file(f'{base}/status/scalable/{stem}.svg', cc_svg)
            add_file(f'{base}/apps/scalable/{stem}.svg', cc_svg)
            for s in sizes_small:
                add_file(f'{base}/status/{s}/{stem}.svg', cc_svg)
                add_file(f'{base}/status/{s}/{stem}.png', cc_pngs[s])
                add_file(f'{base}/panel/{s}/{stem}.png', cc_pngs[s])
                add_file(f'{base}/apps/{s}/{stem}.png', cc_pngs[s])

        # App Grid Launcher icons (pure vector 3x3 colorful squircle + PNGs)
        for stem in ('desert-app', 'raport-app', 'desert-app-plugins', 'org.xfce.appfinder'):
            add_file(f'{base}/apps/scalable/{stem}.svg', app_svg)
            for s in sizes_all:
                add_file(f'{base}/apps/{s}/{stem}.png', app_pngs[s])

    # Also update DESERT-Dark & DESERT so legacy names resolve identical pure-vector RAPort icons
    for stem in ('raport-logo', 'desert-logo'):
        add_file(f'usr/share/icons/DESERT-Dark/apps/symbolic/{stem}.svg', logo_sym_svg)
        add_file(f'usr/share/icons/DESERT/apps/symbolic/{stem}.svg', logo_sym_svg)
        add_file(f'usr/share/icons/DESERT/apps/scalable/{stem}.svg', logo_sym_svg)
    for stem in ('desert-app', 'raport-app', 'desert-app-plugins'):
        add_file(f'usr/share/icons/DESERT/apps/scalable/{stem}.svg', app_svg)
        add_file(f'usr/share/icons/DESERT-Dark/apps/scalable/{stem}.svg', app_svg)
    for stem in ('desert-control-center', 'raport-control-center'):
        for s in (16, 22, 24, 32):
            add_file(f'usr/share/icons/DESERT-Dark/status/{s}/{stem}.svg', cc_svg)
            add_file(f'usr/share/icons/DESERT/status/{s}/{stem}.svg', cc_svg)

    # Populate universal hicolor fallbacks so NO icon theme can ever miss panel icons!
    for s in (16, 22, 24, 32, 48, 64, 128, 256):
        for stem in ('raport-logo', 'desert-logo'):
            add_file(f'usr/share/icons/hicolor/{s}x{s}/apps/{stem}.png', logo_sym_pngs[s])
        add_file(f'usr/share/icons/hicolor/{s}x{s}/apps/raport-os.png', logo_col_pngs[s])
        for stem in ('desert-app', 'raport-app'):
            add_file(f'usr/share/icons/hicolor/{s}x{s}/apps/{stem}.png', app_pngs[s])
    for s in (16, 22, 24, 32, 48, 64):
        for stem in ('desert-control-center', 'raport-control-center'):
            add_file(f'usr/share/icons/hicolor/{s}x{s}/apps/{stem}.png', cc_pngs[s])
            add_file(f'usr/share/icons/hicolor/{s}x{s}/status/{stem}.png', cc_pngs[s])
    for stem, svg_b in [
        ('raport-logo', logo_sym_svg),
        ('desert-logo', logo_sym_svg),
        ('raport-os', logo_col_svg),
        ('desert-app', app_svg),
        ('raport-app', app_svg),
        ('desert-control-center', cc_svg),
        ('raport-control-center', cc_svg),
    ]:
        add_file(f'usr/share/icons/hicolor/scalable/apps/{stem}.svg', svg_b)
    add_file('usr/share/icons/hicolor/scalable/status/desert-control-center.svg', cc_svg)
    add_file('usr/share/icons/hicolor/scalable/status/raport-control-center.svg', cc_svg)

    return files


S_IFMT = 0o170000
S_IFDIR = 0o040000
S_IFLNK = 0o120000

# Paths that the original 5.5.10 payload ships as SYMLINKS and that the faulty
# 1.0.0 builder overwrote with real directories.  RPM can never switch a path
# between directory and non-directory during an upgrade ("file ... conflicts
# with file from package desert-original-evaluation"), so 1.0.1 restores them.
KNOWN_ORIGINAL_DIRECTORY_SYMLINKS = {
    'usr/share/icons/DESERT-Dark/apps/scalable': '../../DESERT/apps/scalable',
}


def _norm_join(base_dir: str, rel: str) -> str:
    parts = [p for p in base_dir.split('/') if p] if not rel.startswith('/') else []
    for comp in rel.split('/'):
        if comp in ('', '.'):
            continue
        if comp == '..':
            if parts:
                parts.pop()
        else:
            parts.append(comp)
    return '/'.join(parts)


def resolve_through_symlinks(tree: dict, path: str, max_hops: int = 40) -> str:
    """Resolve every symlinked ANCESTOR of `path` inside the payload tree (final component untouched)."""
    hops = 0
    parts = path.strip('/').split('/')
    i = 1
    while i < len(parts):
        prefix = '/'.join(parts[:i])
        row = tree.get(prefix)
        if row is not None and (row['mode'] & S_IFMT) == S_IFLNK:
            hops += 1
            if hops > max_hops:
                raise RuntimeError('Symlink loop while resolving ' + path)
            target = row['data'].decode('utf-8')
            parent = prefix.rsplit('/', 1)[0] if '/' in prefix else ''
            resolved = _norm_join(parent, target)
            parts = resolved.split('/') + parts[i:]
            i = 1
            continue
        i += 1
    return '/'.join(parts)


def merge_entry(tree: dict, path: str, mode: int, data: bytes, mtime: int) -> str | None:
    """Insert one generated payload entry WITHOUT ever changing the file type of an existing path.

    - Ancestors that are symlinks in the source payload are followed (files land in the real target).
    - A generated directory never replaces an existing symlink/directory (it is simply skipped).
    - Directory <-> non-directory replacements raise immediately (RPM upgrade conflict class).
    """
    real = resolve_through_symlinks(tree, path)
    parts = real.split('/')
    for i in range(2, len(parts)):
        anc = '/'.join(parts[:i])
        row = tree.get(anc)
        if row is None:
            tree[anc] = {'path': anc, 'mode': 0o040755, 'mtime': mtime, 'data': b''}
        elif (row['mode'] & S_IFMT) != S_IFDIR:
            raise RuntimeError(f'Cannot place {path}: ancestor {anc} is not a directory in source payload')
    existing = tree.get(real)
    new_is_dir = (mode & S_IFMT) == S_IFDIR
    if existing is not None:
        old_type = existing['mode'] & S_IFMT
        if new_is_dir:
            if old_type in (S_IFDIR, S_IFLNK):
                return None  # keep original directory or directory-symlink untouched
            raise RuntimeError(f'Refusing to turn non-directory {real} into a directory')
        if old_type == S_IFDIR:
            raise RuntimeError(f'Refusing to turn directory {real} into a non-directory')
    tree[real] = {'path': real, 'mode': mode, 'mtime': mtime, 'data': data}
    return real


def assert_no_directory_type_changes(original_types: dict, tree: dict) -> None:
    """Fail the build if any original path switches between directory and non-directory, or sits below a symlink."""
    changed = []
    for path, old_type in original_types.items():
        row = tree.get(path)
        if row is None:
            continue
        new_type = row['mode'] & S_IFMT
        if (old_type == S_IFDIR) != (new_type == S_IFDIR):
            changed.append(f'{path}: {oct(old_type)} -> {oct(new_type)}')
    if changed:
        raise RuntimeError('Directory/non-directory type changes would break RPM upgrade: ' + '; '.join(changed[:10]))
    symlinks = {p for p, r in tree.items() if (r['mode'] & S_IFMT) == S_IFLNK}
    below = []
    for p in tree:
        parts = p.split('/')
        for i in range(1, len(parts)):
            if '/'.join(parts[:i]) in symlinks:
                below.append(p)
                break
    if below:
        raise RuntimeError('Payload entries below symlinked directories: ' + ', '.join(sorted(below)[:10]))


def transform_source_rpm(
    source_rpm: Path,
    super_key_elf: Path,
    output_rpm: Path,
    hashes_json: Path | None = None,
) -> dict:
    raw = source_rpm.read_bytes()
    _, _, sig_end = parse_rpm_header(raw, 96)
    hdr_pos = (sig_end + 7) & ~7
    hdr_tags, hdr_store, payload_pos = parse_rpm_header(raw, hdr_pos)

    req_flags = decode_tag(hdr_tags, hdr_store, 1048)
    req_names = decode_tag(hdr_tags, hdr_store, 1049)
    req_vers = decode_tag(hdr_tags, hdr_store, 1050)

    cpio_raw = zstd_decompress(raw[payload_pos:])
    del raw
    src_entries = unpack_cpio(cpio_raw)
    del cpio_raw

    tree: dict[str, dict] = {row['path']: dict(row) for row in src_entries}
    del src_entries
    original_types = {p: (r['mode'] & S_IFMT) for p, r in tree.items()}

    # 1. Audit & repair file modes (fix 0600 usr/local/bin/desert.conf!)
    for path, row in tree.items():
        mode = row['mode']
        ftype = mode & 0o170000
        if ftype == 0o040000:
            row['mode'] = 0o040755
        elif ftype == 0o100000:
            if (mode & 0o111) != 0:
                row['mode'] = 0o100755
            else:
                row['mode'] = 0o100644

    def put(path: str, data: bytes, mode: int = 0o100644, mtime: int = BUILD_TIMESTAMP):
        merge_entry(tree, path, mode, data, mtime)

    # 2. Install world-readable picom configs + resilient launcher + session helpers + raport-super-key
    put('usr/local/bin/desert.conf', RAPORT_PICOM_CONF.encode('utf-8'), 0o100644)
    put('usr/local/bin/raport.conf', RAPORT_PICOM_CONF.encode('utf-8'), 0o100644)
    put('usr/local/bin/desert-picom', RAPORT_PICOM_LAUNCHER.encode('utf-8'), 0o100755)
    put('usr/local/bin/raport-picom', RAPORT_PICOM_LAUNCHER.encode('utf-8'), 0o100755)
    put('usr/local/bin/desert-session-comand', RAPORT_SESSION_COMMAND.encode('utf-8'), 0o100755)
    put('usr/local/bin/raport-session-command', RAPORT_SESSION_COMMAND.encode('utf-8'), 0o100755)
    put('usr/local/bin/raport-super-key', super_key_elf.read_bytes(), 0o100755)

    # 3. Update Settings / Software wrappers & sitecustomize UI rebranding hook
    put('opt/desert-compat/software-native-api/sitecustomize.py', RAPORT_SITECUSTOMIZE.encode('utf-8'), 0o100644)
    put('usr/local/bin/desert-settings', RAPORT_SETTINGS_WRAPPER.encode('utf-8'), 0o100755)
    put('usr/local/bin/raport-settings', RAPORT_SETTINGS_WRAPPER.encode('utf-8'), 0o100755)
    put('usr/local/bin/desert-software', RAPORT_SOFTWARE_WRAPPER.encode('utf-8'), 0o100755)
    put('usr/local/bin/raport-software', RAPORT_SOFTWARE_WRAPPER.encode('utf-8'), 0o100755)

    # 4. Upgrade GTK3 CSS in DESERT-Dark & DESERT AND clone full RAPort-Dark & RAPort themes!
    css_patch = RAPORT_PANEL_DOCK_CSS.encode('utf-8')
    for src_theme, dst_theme in [('DESERT-Dark', 'RAPort-Dark'), ('DESERT', 'RAPort')]:
        gtk3_key = f'usr/share/themes/{src_theme}/gtk-3.0/gtk.css'
        if gtk3_key in tree and b'RAPort OS 1.0 Panel' not in tree[gtk3_key]['data']:
            tree[gtk3_key]['data'] = tree[gtk3_key]['data'] + b'\n' + css_patch

        prefix = f'usr/share/themes/{src_theme}'
        dst_prefix = f'usr/share/themes/{dst_theme}'
        matching = [k for k in list(tree.keys()) if k == prefix or k.startswith(prefix + '/')]
        for k in matching:
            rel_tail = k[len(prefix):]
            nk = dst_prefix + rel_tail
            row_copy = dict(tree[k])
            row_copy['path'] = nk
            if nk.endswith('/index.theme') and (row_copy['mode'] & 0o170000) == 0o100000:
                txt = row_copy['data'].decode('utf-8', 'replace')
                txt = txt.replace('DESERT-Dark', 'RAPort-Dark').replace('DESERT-White', 'RAPort-White').replace('DESERT', 'RAPort')
                row_copy['data'] = txt.encode('utf-8')
            tree[nk] = row_copy

    # 5. Fix DESERT-Dark & DESERT icon index.theme fallback (`gnome` -> `Adwaita,hicolor`)
    for idx_key in ('usr/share/icons/DESERT-Dark/index.theme', 'usr/share/icons/DESERT/index.theme', 'usr/share/icons/DESERT-Dark-Glass/index.theme'):
        if idx_key in tree:
            txt = tree[idx_key]['data'].decode('utf-8', 'replace')
            txt = txt.replace('gnome', 'Adwaita')
            if 'DESERT-Dark/index.theme' in idx_key and 'apps/scalable' not in txt:
                txt = txt.replace('Directories=', 'Directories=apps/scalable,')
                txt += '\n[apps/scalable]\nContext=Applications\nSize=64\nMinSize=16\nMaxSize=512\nType=Scalable\n'
            tree[idx_key]['data'] = txt.encode('utf-8')

    # 6. Inject RAPort-Dark, RAPort, RAPort-White, DESERT*, and hicolor pure-vector + PNG icons
    icon_entries = build_raport_icon_entries(BUILD_TIMESTAMP)
    for path in sorted(icon_entries, key=lambda p: (p.count('/'), p)):
        mode, data = icon_entries[path]
        merge_entry(tree, path, mode, data, BUILD_TIMESTAMP)

    # 7. Wallpaper RAPort-v1.jpg alongside DESERT-v1.jpg
    if 'usr/share/backgrounds/DESERT-v1.jpg' in tree:
        put('usr/share/backgrounds/RAPort-v1.jpg', tree['usr/share/backgrounds/DESERT-v1.jpg']['data'], 0o100644)

    # 8. Branded .desktop entries
    for dpath, content in DESKTOP_ENTRIES.items():
        put(dpath, content.encode('utf-8'), 0o100644)

    # 9. Rebrand all existing .mo gettext files + add English & Indonesian catalogs
    for k in list(tree.keys()):
        if k.startswith('usr/share/desert-locale/') and k.endswith('.mo') and (tree[k]['mode'] & 0o170000) == 0o100000:
            cat = parse_mo(tree[k]['data'])
            if cat:
                updated = {msgid: rebrand_catalog_text(msgstr) for msgid, msgstr in cat.items()}
                tree[k]['data'] = build_mo(updated)

    for domain_file, lang_map in EN_ID_CATALOGS.items():
        for lang_code, pairs in lang_map.items():
            targets = [lang_code] + (['en_US', 'en_GB'] if lang_code == 'en' else (['id_ID'] if lang_code == 'id' else []))
            for tlang in targets:
                mo_key = f'usr/share/desert-locale/{tlang}/LC_MESSAGES/{domain_file}'
                existing = parse_mo(tree[mo_key]['data']) if mo_key in tree else {}
                existing.setdefault('', 'Content-Type: text/plain; charset=UTF-8\n')
                existing.update(pairs)
                put(mo_key, build_mo(existing), 0o100644)

    # 10. Exact same-length display-string rebranding in Vala/C ELFs
    for elf_key, replacements in SAFE_ELF_DISPLAY_REPLACEMENTS.items():
        if elf_key in tree:
            blob = tree[elf_key]['data']
            for old_b, new_b in replacements:
                assert len(old_b) == len(new_b), (old_b, new_b)
                blob = blob.replace(old_b, new_b)
            tree[elf_key]['data'] = blob

    # 10b. Sync fixed application_identity.py & RAPort OS 3-panel XFCE profile inside RPM
    app_id_src = Path(__file__).resolve().parents[1] / 'scripts/application_identity.py'
    if app_id_src.is_file():
        put('usr/libexec/desert-application-identity.py', app_id_src.read_bytes(), 0o100755)

    raport_panel_xml = (
        "<?xml version='1.0' encoding='UTF-8'?>\n"
        '<channel name="xfce4-panel" version="1.0">\n'
        '  <property name="panels" type="array">\n'
        '    <value type="int" value="1" />\n'
        '    <value type="int" value="2" />\n'
        '    <value type="int" value="3" />\n'
        '    <property name="panel-1" type="empty">\n'
        '      <property name="position" type="string" value="p=6;x=960;y=14" />\n'
        '      <property name="length" type="uint" value="100" />\n'
        '      <property name="position-locked" type="bool" value="true" />\n'
        '      <property name="size" type="uint" value="28" />\n'
        '      <property name="plugin-ids" type="array">\n'
        '        <value type="int" value="1" />\n'
        '        <value type="int" value="2" />\n'
        '        <value type="int" value="3" />\n'
        '        <value type="int" value="4" />\n'
        '        <value type="int" value="5" />\n'
        '        <value type="int" value="6" />\n'
        '        <value type="int" value="7" />\n'
        '        <value type="int" value="8" />\n'
        '        <value type="int" value="9" />\n'
        '        <value type="int" value="10" />\n'
        '        <value type="int" value="11" />\n'
        '        <value type="int" value="12" />\n'
        '        <value type="int" value="13" />\n'
        '        <value type="int" value="21" />\n'
        '        <value type="int" value="14" />\n'
        '      </property>\n'
        '    </property>\n'
        '    <property name="panel-2" type="empty">\n'
        '      <property name="position" type="string" value="p=8;x=18;y=1052" />\n'
        '      <property name="size" type="uint" value="64" />\n'
        '      <property name="length" type="double" value="1" />\n'
        '      <property name="position-locked" type="bool" value="true" />\n'
        '      <property name="icon-size" type="uint" value="0" />\n'
        '      <property name="plugin-ids" type="array">\n'
        '        <value type="int" value="15" />\n'
        '        <value type="int" value="16" />\n'
        '        <value type="int" value="17" />\n'
        '        <value type="int" value="18" />\n'
        '      </property>\n'
        '      <property name="autohide-behavior" type="uint" value="0" />\n'
        '    </property>\n'
        '    <property name="panel-3" type="empty">\n'
        '      <property name="position" type="string" value="p=10;x=960;y=1052" />\n'
        '      <property name="size" type="uint" value="64" />\n'
        '      <property name="length" type="double" value="1" />\n'
        '      <property name="autohide-behavior" type="uint" value="0" />\n'
        '      <property name="plugin-ids" type="array">\n'
        '        <value type="int" value="19" />\n'
        '        <value type="int" value="24" />\n'
        '        <value type="int" value="22" />\n'
        '      </property>\n'
        '      <property name="position-locked" type="bool" value="true" />\n'
        '    </property>\n'
        '  </property>\n'
        '  <property name="plugins" type="empty">\n'
        '    <property name="plugin-1" type="string" value="separator">\n'
        '      <property name="expand" type="bool" value="false" />\n'
        '      <property name="style" type="uint" value="0" />\n'
        '    </property>\n'
        '    <property name="plugin-2" type="string" value="desert-menu">\n'
        '      <property name="items" type="empty" />\n'
        '    </property>\n'
        '    <property name="plugin-3" type="string" value="wckbuttons">\n'
        '      <property name="show-home" type="bool" value="false" />\n'
        '    </property>\n'
        '    <property name="plugin-4" type="string" value="desert-global-menu">\n'
        '      <property name="items" type="empty" />\n'
        '    </property>\n'
        '    <property name="plugin-5" type="string" value="separator">\n'
        '      <property name="style" type="uint" value="0" />\n'
        '      <property name="expand" type="bool" value="true" />\n'
        '    </property>\n'
        '    <property name="plugin-6" type="string" value="xkb">\n'
        '      <property name="display-type" type="uint" value="2" />\n'
        '      <property name="display-name" type="uint" value="1" />\n'
        '    </property>\n'
        '    <property name="plugin-7" type="string" value="separator">\n'
        '      <property name="style" type="uint" value="0" />\n'
        '    </property>\n'
        '    <property name="plugin-8" type="string" value="power-manager-plugin" />\n'
        '    <property name="plugin-9" type="string" value="separator">\n'
        '      <property name="style" type="uint" value="0" />\n'
        '    </property>\n'
        '    <property name="plugin-10" type="string" value="systray">\n'
        '      <property name="icon-size" type="int" value="20" />\n'
        '      <property name="known-items" type="empty" />\n'
        '      <property name="menu-is-primary" type="bool" value="true" />\n'
        '      <property name="square-icons" type="bool" value="true" />\n'
        '      <property name="hide-new-items" type="bool" value="false" />\n'
        '      <property name="single-row" type="bool" value="true" />\n'
        '    </property>\n'
        '    <property name="plugin-11" type="string" value="pulseaudio">\n'
        '      <property name="enable-keyboard-shortcuts" type="bool" value="true" />\n'
        '    </property>\n'
        '    <property name="plugin-12" type="string" value="indicator">\n'
        '      <property name="known-indicators" type="array">\n'
        '        <value type="string" value="libayatana-application.so" />\n'
        '      </property>\n'
        '    </property>\n'
        '    <property name="plugin-13" type="string" value="desert-control-center">\n'
        '      <property name="items" type="empty" />\n'
        '    </property>\n'
        '    <property name="plugin-21" type="string" value="desert-datetime">\n'
        '      <property name="items" type="empty" />\n'
        '    </property>\n'
        '    <property name="plugin-14" type="string" value="separator">\n'
        '      <property name="style" type="uint" value="0" />\n'
        '    </property>\n'
        '    <property name="plugin-15" type="string" value="separator">\n'
        '      <property name="style" type="uint" value="0" />\n'
        '    </property>\n'
        '    <property name="plugin-16" type="string" value="launcher">\n'
        '      <property name="style" type="empty" />\n'
        '      <property name="items" type="array">\n'
        '        <value type="string" value="xfdashboard.desktop" />\n'
        '      </property>\n'
        '      <property name="disable-tooltips" type="bool" value="false" />\n'
        '      <property name="show-label" type="bool" value="false" />\n'
        '    </property>\n'
        '    <property name="plugin-17" type="string" value="desert-weather">\n'
        '      <property name="items" type="empty" />\n'
        '    </property>\n'
        '    <property name="plugin-18" type="string" value="separator">\n'
        '      <property name="style" type="uint" value="0" />\n'
        '    </property>\n'
        '    <property name="plugin-19" type="string" value="docklike" />\n'
        '    <property name="plugin-24" type="string" value="separator">\n'
        '      <property name="style" type="uint" value="2" />\n'
        '    </property>\n'
        '    <property name="plugin-22" type="string" value="desert-app">\n'
        '      <property name="items" type="empty" />\n'
        '    </property>\n'
        '  </property>\n'
        '  <property name="configver" type="int" value="2" />\n'
        '</channel>\n'
    ).encode('utf-8')
    for pxml in (
        'opt/desert-compat/profile/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml',
        'opt/desert-compat/profile/.config/xfce4/panel/default.xml',
    ):
        if pxml in tree or 'opt/desert-compat/profile' in tree:
            put(pxml, raport_panel_xml, 0o100644)

    xset_key = 'opt/desert-compat/profile/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml'
    if xset_key in tree:
        xs = tree[xset_key]['data'].decode('utf-8', 'replace')
        xs = xs.replace('value="DESERT-Dark"', 'value="RAPort-Dark"')
        xs = xs.replace('name="FallbackIconTheme" type="string" value="gnome"', 'name="FallbackIconTheme" type="string" value="Adwaita"')
        xs = xs.replace('name="CursorThemeName" type="string" value="DESERT"', 'name="CursorThemeName" type="string" value="RAPort-White"')
        put(xset_key, xs.encode('utf-8'), 0o100644)

    xfwm_key = 'opt/desert-compat/profile/.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml'
    if xfwm_key in tree:
        xw = tree[xfwm_key]['data'].decode('utf-8', 'replace').replace('value="DESERT-Dark"', 'value="RAPort-Dark"')
        put(xfwm_key, xw.encode('utf-8'), 0o100644)

    noti_key = 'opt/desert-compat/profile/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-notifyd.xml'
    if noti_key in tree:
        nt = tree[noti_key]['data'].decode('utf-8', 'replace').replace('value="DESERT"', 'value="RAPort"')
        put(noti_key, nt.encode('utf-8'), 0o100644)

    # 11. Refresh internal hash manifests so package self-consistency remains intact
    if 'opt/desert-compat/original-hashes.json' in tree:
        oh = json.loads(tree['opt/desert-compat/original-hashes.json']['data'].decode('utf-8'))
        for row in oh:
            so_key = f"usr/lib64/xfce4/panel/plugins/lib{row['module']}.so"
            if so_key in tree:
                row['sha256'] = hashlib.sha256(tree[so_key]['data']).hexdigest()
        put('opt/desert-compat/original-hashes.json', (json.dumps(oh, indent=2) + '\n').encode('utf-8'), 0o100644)

    if 'opt/desert-compat/helper-manifest.json' in tree:
        hm = json.loads(tree['opt/desert-compat/helper-manifest.json']['data'].decode('utf-8'))
        for row in hm:
            rbin = row.get('runtime_binary', '/usr/local/bin/' + row['name']).lstrip('/')
            if rbin in tree:
                row['sha256'] = hashlib.sha256(tree[rbin]['data']).hexdigest()
        put('opt/desert-compat/helper-manifest.json', (json.dumps(hm, indent=2) + '\n').encode('utf-8'), 0o100644)

    # Verify zero non-world-readable entries exist anywhere in the RPM!
    unreadable = [
        p for p, r in tree.items()
        if ((r['mode'] & 0o170000) in (0o100000, 0o040000)) and ((r['mode'] & 0o004) == 0)
    ]
    if unreadable:
        raise RuntimeError(f'Unreadable RPM entries remain: {unreadable[:5]}')

    assert_no_directory_type_changes(original_types, tree)
    return finalize_raport_rpm(tree, req_flags, req_names, req_vers, output_rpm, hashes_json)


def finalize_raport_rpm(tree, req_flags, req_names, req_vers, output_rpm: Path, hashes_json: Path | None = None) -> dict:
    """Assemble the final raport-os-desktop RPM from a payload tree and optionally write the hash manifest."""
    rpm_bytes = assemble_rpm(
        pkg_name=PACKAGE_NAME,
        pkg_version=PACKAGE_VERSION,
        pkg_release=PACKAGE_RELEASE,
        summary='RAPort OS Desktop Environment, Themes, Icons, Plugins & Helpers for Fedora XFCE',
        description=(
            'Complete RAPort OS desktop environment package for Fedora 45+ XFCE X11 laptops, '
            'including RAPort-Dark themes, pure-vector & PNG icon sets, unified Docklike + App Grid '
            'layout, top-bar Control Center & DateTime, picom rounded-glass compositor config, '
            'and XInput2 Super-key launcher daemon.'
        ),
        license_name='GPL-3.0-or-later AND MIT AND CC-BY-SA-4.0',
        entries=list(tree.values()),
        require_flags=req_flags,
        require_names=req_names,
        require_versions=req_vers,
        provide_flags=[8, 8, 8, 8],
        provide_names=[
            PACKAGE_NAME,
            f'{PACKAGE_NAME}(x86-64)',
            'desert-original-evaluation',
            'desert-original-evaluation(x86-64)',
        ],
        provide_versions=[
            f'{PACKAGE_VERSION}-{PACKAGE_RELEASE}',
            f'{PACKAGE_VERSION}-{PACKAGE_RELEASE}',
            f'5.5.11-{PACKAGE_RELEASE}',
            f'5.5.11-{PACKAGE_RELEASE}',
        ],
        obsolete_flags=[2],  # RPMSENSE_LESS
        obsolete_names=['desert-original-evaluation'],
        obsolete_versions=['5.5.11'],
        postin_script=POSTIN_SCRIPT,
        postun_script=POSTUN_SCRIPT,
        zstd_level=6,
    )

    output_rpm.parent.mkdir(parents=True, exist_ok=True)
    output_rpm.write_bytes(rpm_bytes)
    rpm_sha256 = hashlib.sha256(rpm_bytes).hexdigest()

    if hashes_json is not None:
        tracked_files = [
            'usr/share/themes/RAPort-Dark/index.theme',
            'usr/share/themes/RAPort-Dark/gtk-3.0/gtk.css',
            'usr/share/themes/RAPort-Dark/xfwm4/themerc',
            'usr/share/themes/RAPort/index.theme',
            'usr/share/themes/RAPort/gtk-3.0/gtk.css',
            'usr/share/icons/RAPort-Dark/index.theme',
            'usr/share/icons/RAPort/index.theme',
            'usr/share/icons/RAPort-White/index.theme',
            'usr/share/icons/hicolor/scalable/apps/desert-app.svg',
            'usr/share/icons/hicolor/scalable/apps/desert-control-center.svg',
            'usr/share/icons/hicolor/scalable/apps/raport-logo.svg',
            'usr/share/backgrounds/RAPort-v1.jpg',
            'usr/local/bin/raport-super-key',
            'usr/local/bin/raport.conf',
            'usr/local/bin/desert.conf',
            'usr/lib64/xfce4/panel/plugins/libdesertmenu.so',
            'usr/lib64/xfce4/panel/plugins/libdesertglobalmenu.so',
            'usr/lib64/xfce4/panel/plugins/libdesertcontrolcenter.so',
            'usr/lib64/xfce4/panel/plugins/libdesertweather.so',
            'usr/lib64/xfce4/panel/plugins/libdocklike.so',
            'usr/lib64/xfce4/panel/plugins/libdesertdatetime.so',
            'usr/lib64/xfce4/panel/plugins/libdesertapp.so',
        ]
        hashes_doc = {
            '/' + rel: hashlib.sha256(tree[rel]['data']).hexdigest()
            for rel in tracked_files
        }
        hashes_json.write_text(json.dumps(hashes_doc, indent=2) + '\n', encoding='utf-8')

    return {
        'output_rpm': str(output_rpm),
        'bytes': len(rpm_bytes),
        'sha256': rpm_sha256,
        'entry_count': len(tree),
    }


def rebuild_from_previous_release(previous_rpm: Path, output_rpm: Path, hashes_json: Path | None = None) -> dict:
    """Re-emit an already-built raport-os-desktop payload under the current version, restoring
    directory symlinks of the original 5.5.10 payload that the 1.0.0 builder had replaced."""
    raw = previous_rpm.read_bytes()
    _, _, sig_end = parse_rpm_header(raw, 96)
    hdr_tags, hdr_store, payload_pos = parse_rpm_header(raw, (sig_end + 7) & ~7)
    req_flags = decode_tag(hdr_tags, hdr_store, 1048)
    req_names = decode_tag(hdr_tags, hdr_store, 1049)
    req_vers = decode_tag(hdr_tags, hdr_store, 1050)
    tree = {row['path']: dict(row) for row in unpack_cpio(zstd_decompress(raw[payload_pos:]))}
    del raw
    restored = []
    for link_path, target in KNOWN_ORIGINAL_DIRECTORY_SYMLINKS.items():
        row = tree.get(link_path)
        if row is not None and (row['mode'] & S_IFMT) == S_IFDIR:
            link_parent = link_path.rsplit('/', 1)[0]
            real_dir = _norm_join(link_parent, target)
            if (tree.get(real_dir, {}).get('mode', 0) & S_IFMT) != S_IFDIR:
                raise RuntimeError(f'Symlink target {real_dir} missing for {link_path}')
            for child in sorted(p for p in tree if p.startswith(link_path + '/')):
                moved = real_dir + child[len(link_path):]
                crow = tree.pop(child)
                if moved not in tree:
                    crow['path'] = moved
                    tree[moved] = crow
            tree[link_path] = {'path': link_path, 'mode': 0o120777, 'mtime': BUILD_TIMESTAMP, 'data': target.encode('utf-8')}
            restored.append(link_path)
    expected_types = {p: S_IFLNK for p in KNOWN_ORIGINAL_DIRECTORY_SYMLINKS}
    assert_no_directory_type_changes(expected_types, tree)
    result = finalize_raport_rpm(tree, req_flags, req_names, req_vers, output_rpm, hashes_json)
    result['restored_directory_symlinks'] = restored
    return result


def build_synthetic_pair(out_dir: Path, super_key_elf: Path) -> dict:
    """Build synthetic 5.5.10 + 1.0.1 RPMs in CI to test real Fedora 45 DNF5 upgrade & icons."""
    out_dir.mkdir(parents=True, exist_ok=True)
    old_rpm = out_dir / 'desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm'
    new_rpm = out_dir / f'{PACKAGE_NAME}-{PACKAGE_VERSION}-{PACKAGE_RELEASE}.x86_64.rpm'

    old_entries = [
        {'path': 'usr/local/bin/desert.conf', 'mode': 0o100600, 'mtime': BUILD_TIMESTAMP, 'data': b'backend = "glx";\n'},
        {'path': 'usr/share/themes/DESERT-Dark/gtk-3.0/gtk.css', 'mode': 0o100644, 'mtime': BUILD_TIMESTAMP, 'data': b'/* base */\n'},
        {'path': 'usr/share/themes/DESERT/gtk-3.0/gtk.css', 'mode': 0o100644, 'mtime': BUILD_TIMESTAMP, 'data': b'/* light */\n'},
        {'path': 'usr/share/icons/DESERT-Dark/index.theme', 'mode': 0o100644, 'mtime': BUILD_TIMESTAMP, 'data': b'[Icon Theme]\nName=DESERT-Dark\nInherits=DESERT,gnome,hicolor\nDirectories=status/24\n\n[status/24]\nContext=Status\nSize=24\nType=Fixed\n'},
        {'path': 'usr/share/icons/DESERT/apps/scalable/desert-legacy.svg', 'mode': 0o100644, 'mtime': BUILD_TIMESTAMP, 'data': b'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"/>'},
        # Real 5.5.10 payload ships DESERT-Dark/apps/scalable as a SYMLINK; upgrades must keep it one.
        {'path': 'usr/share/icons/DESERT-Dark/apps', 'mode': 0o040755, 'mtime': BUILD_TIMESTAMP, 'data': b''},
        {'path': 'usr/share/icons/DESERT-Dark/apps/scalable', 'mode': 0o120777, 'mtime': BUILD_TIMESTAMP, 'data': b'../../DESERT/apps/scalable'},
        {'path': 'usr/share/icons/DESERT/index.theme', 'mode': 0o100644, 'mtime': BUILD_TIMESTAMP, 'data': b'[Icon Theme]\nName=DESERT\nInherits=hicolor\nDirectories=apps/scalable\n\n[apps/scalable]\nContext=Applications\nSize=64\nMinSize=16\nMaxSize=512\nType=Scalable\n'},
        {'path': 'usr/share/icons/DESERT-White/cursors', 'mode': 0o040755, 'mtime': BUILD_TIMESTAMP, 'data': b''},
        {'path': 'usr/share/backgrounds/DESERT-v1.jpg', 'mode': 0o100644, 'mtime': BUILD_TIMESTAMP, 'data': b'JPEG_PLACEHOLDER'},
    ]
    old_bytes = assemble_rpm(
        pkg_name='desert-original-evaluation',
        pkg_version='5.5.10',
        pkg_release='1.fc45',
        summary='Synthetic 0.5.0 base RPM for Fedora 45 upgrade smoke test',
        description='Synthetic 0.5.0 base RPM for Fedora 45 DNF5 upgrade smoke test.',
        license_name='GPL-3.0-or-later',
        entries=old_entries,
        require_flags=[0],
        require_names=['/usr/bin/sh'],
        require_versions=[''],
        provide_flags=[8, 8],
        provide_names=['desert-original-evaluation', 'desert-original-evaluation(x86-64)'],
        provide_versions=['5.5.10-1.fc45', '5.5.10-1.fc45'],
        zstd_level=3,
    )
    old_rpm.write_bytes(old_bytes)
    # Negative control reproducing the faulty 1.0.0 payload (directory replacing the original symlink).
    faulty_rpm = out_dir / 'faulty-dir-over-symlink.rpm'
    faulty_rpm.write_bytes(assemble_rpm(
        pkg_name='raport-faulty-fixture',
        pkg_version='1.0.0',
        pkg_release='1.fc45',
        summary='Negative control: directory replaces a symlink',
        description='Negative control for the installer directory/symlink type preflight.',
        license_name='GPL-3.0-or-later',
        entries=[
            {'path': 'usr/share/icons/DESERT-Dark/apps', 'mode': 0o040755, 'mtime': BUILD_TIMESTAMP, 'data': b''},
            {'path': 'usr/share/icons/DESERT-Dark/apps/scalable', 'mode': 0o040755, 'mtime': BUILD_TIMESTAMP, 'data': b''},
        ],
        require_flags=[0],
        require_names=['/usr/bin/sh'],
        require_versions=[''],
        provide_flags=[8],
        provide_names=['raport-faulty-fixture'],
        provide_versions=['1.0.0-1.fc45'],
        zstd_level=3,
    ))
    res = transform_source_rpm(old_rpm, super_key_elf, new_rpm)
    return {'old_rpm': str(old_rpm), 'new_rpm': str(new_rpm), 'faulty_rpm': str(faulty_rpm), **res}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-rpm', type=Path)
    parser.add_argument('--super-key-elf', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--hashes-json', type=Path, default=None)
    parser.add_argument('--synthetic-smoke-dir', type=Path, default=None)
    parser.add_argument('--rebuild-from', type=Path, default=None,
                        help='Re-emit a previous raport-os-desktop RPM under the current version with type-safe payload')
    args = parser.parse_args()

    if args.rebuild_from is not None:
        if not args.output:
            parser.error('--output is required with --rebuild-from')
        print(json.dumps(rebuild_from_previous_release(args.rebuild_from, args.output, args.hashes_json), indent=2))
        return

    if args.super_key_elf is None:
        parser.error('--super-key-elf is required unless --rebuild-from is set')
    if args.synthetic_smoke_dir is not None:
        print(json.dumps(build_synthetic_pair(args.synthetic_smoke_dir, args.super_key_elf), indent=2))
        return
    if not args.source_rpm or not args.output:
        parser.error('--source-rpm and --output are required unless --synthetic-smoke-dir is set')
    print(json.dumps(transform_source_rpm(args.source_rpm, args.super_key_elf, args.output, args.hashes_json), indent=2))


if __name__ == '__main__':
    main()
