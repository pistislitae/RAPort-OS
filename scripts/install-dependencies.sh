#!/usr/bin/env bash
# Optional: run on the target Fedora machine, not in the Arena workspace.
set -Eeuo pipefail
. /etc/os-release
[[ "$ID" == fedora && "$VERSION_ID" == 45 ]] || { echo 'Requires Fedora 45'; exit 1; }
[[ $(id -u) != 0 ]] || { echo 'Run as normal desktop user; sudo is used only for DNF.'; exit 1; }
sudo dnf install -y python3 python3-cairosvg python3-gobject python3-pillow \
  xfce4-panel xfce4-settings xfwm4 xfdesktop Thunar xfce4-appfinder \
  xfce4-terminal xfce4-screenshooter mousepad picom wmctrl fontconfig \
  dejavu-sans-fonts dejavu-sans-mono-fonts adwaita-icon-theme
printf '\nDependencies installed. Log out before applying/rolling back the appearance.\n'
