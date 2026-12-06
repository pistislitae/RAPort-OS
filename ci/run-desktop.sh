#!/usr/bin/env bash
set -Eeuo pipefail
: "${RESOLUTION:?}" "${PROFILE:?}"
[[ "$RESOLUTION" =~ ^(1920x1080|1366x768)$ ]] || exit 2
[[ "$PROFILE" =~ ^(native|xrender|glass)$ ]] || exit 2
export XDG_RUNTIME_DIR=/tmp/raport-runtime
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"
WIDTH="${RESOLUTION%x*}"
HEIGHT="${RESOLUTION#*x}"
# Rollback round-trip is exercised before starting the D-Bus/XFCE processes.
mkdir -p "$HOME/.config/gtk-3.0"
# Non-personal demo directories in the disposable CI account only.
for folder in Desktop Documents Downloads Music Pictures Videos Public Templates; do
  mkdir -p "$HOME/$folder"
done
printf 'RAPort OS visual CI demo account; Fedora userland under Xvfb.\n' > "$HOME/Documents/About RAPort OS.txt"
printf '/* rollback sentinel */\n' > "$HOME/.config/gtk-3.0/gtk.css"
cp "$HOME/.config/gtk-3.0/gtk.css" /tmp/raport-original.css
python3 scripts/install.py install --assets payload --profile "$PROFILE" --width "$WIDTH" --height "$HEIGHT"
python3 scripts/install.py rollback
cmp /tmp/raport-original.css "$HOME/.config/gtk-3.0/gtk.css"
[[ ! -e "$HOME/.themes/DESERT-Dark" ]]
python3 scripts/install.py install --assets payload --profile "$PROFILE" --width "$WIDTH" --height "$HEIGHT"
timeout 160 dbus-run-session -- bash ci/session.sh
