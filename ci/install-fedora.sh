#!/usr/bin/env bash
set -Eeuo pipefail
. /etc/os-release
[[ "$ID" == fedora && "$VERSION_ID" == 45 ]] || { echo 'Desktop test requires Fedora 45; no Ubuntu fallback.'; exit 1; }
dnf -y install \
    python3 python3-gobject python3-cairo python3-pillow python3-cairosvg \
    xfce4-session xfce4-panel xfce4-settings xfwm4 xfdesktop Thunar \
    xfce4-terminal xfce4-appfinder xfce4-screenshooter mousepad \
    /usr/bin/Xvfb /usr/bin/xauth /usr/bin/xdpyinfo /usr/bin/xprop /usr/bin/xwininfo \
    dbus-daemon xdotool wmctrl procps-ng fontconfig \
    dejavu-sans-fonts dejavu-sans-mono-fonts adwaita-icon-theme \
    picom mesa-dri-drivers /usr/bin/glxinfo desktop-file-utils shadow-utils util-linux exo
for package in xfce4-docklike-plugin xfce4-pulseaudio-plugin gtk-murrine-engine nm-connection-editor pavucontrol xfce4-power-manager; do
  if dnf -y install "$package"; then echo "$package=installed";
  else echo "$package=unavailable"; fi
done > /opt/raport-optional-packages.log 2>&1
getent passwd tester >/dev/null || useradd --create-home --uid 1000 --shell /bin/bash tester
ln -sfn "$GITHUB_WORKSPACE" /repo
mkdir -p artifacts
chown tester:tester artifacts
chmod -R a+rX payload
