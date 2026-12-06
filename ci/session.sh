#!/usr/bin/env bash
set -Eeuo pipefail
export DISPLAY=:99
export LIBGL_ALWAYS_SOFTWARE=1
export XDG_CURRENT_DESKTOP=XFCE XDG_SESSION_TYPE=x11
OUT="/repo/artifacts/${RESOLUTION}-${PROFILE}"
mkdir -p "$OUT"
cp /etc/os-release "$OUT/os-release.txt"
uname -a > "$OUT/shared-host-kernel.txt"
cleanup() { jobs -pr | xargs -r kill 2>/dev/null || true; }
trap cleanup EXIT
Xvfb :99 -screen 0 "${RESOLUTION}x24" -nolisten tcp +extension COMPOSITE +extension RENDER +extension GLX >"$OUT/xvfb.log" 2>&1 &
for _ in {1..50}; do
  if xdpyinfo >/dev/null 2>&1; then break; fi
  sleep .2
done
xdpyinfo >"$OUT/xdpyinfo.txt"
xfsettingsd --no-daemon >"$OUT/xfsettingsd.log" 2>&1 &
xfwm4 >"$OUT/xfwm4.log" 2>&1 &
xfdesktop >"$OUT/xfdesktop.log" 2>&1 &
xfce4-panel >"$OUT/panel.log" 2>&1 &
sleep 7
if [[ "$PROFILE" != native ]]; then
  picom --config "$HOME/.config/picom/raport.conf" >"$OUT/picom.log" 2>&1 &
  sleep 3
  pgrep -u "$(id -u)" -x picom >/dev/null
fi
# Set the actual monitor/workspace properties discovered in this X server.
while IFS= read -r property; do
  xfconf-query -c xfce4-desktop -p "$property" -s "$HOME/.local/share/raport-os/wallpaper.png"
done < <(xfconf-query -c xfce4-desktop -l | grep '/last-image$')
xfdesktop --reload
sleep 3
for process in xfwm4 xfdesktop xfce4-panel xfsettingsd; do
  pgrep -u "$(id -u)" -x "$process" >/dev/null || { echo "Missing core process: $process"; exit 1; }
done
capture() { xfce4-screenshooter --fullscreen --save "$OUT/$1.png"; }
capture 01-desktop
thunar "$HOME" >"$OUT/thunar.log" 2>&1 &
timeout 25 xdotool search --sync --onlyvisible --class Thunar >"$OUT/thunar-window.txt"
wmctrl -r 'Thunar' -e 0,220,120,900,600 || true
sleep 2
capture 02-files
python3 "$HOME/.local/share/raport-os/control_center.py" >"$OUT/control-center.log" 2>&1 &
timeout 25 xdotool search --sync --onlyvisible --name 'RAPort · Control Center' >"$OUT/control-window.txt"
sleep 2
capture 03-control-center
# Close the actual GTK window via window-manager protocol; do not kill its X client connection.
wmctrl -c 'RAPort · Control Center'
xfce4-appfinder >"$OUT/appfinder.log" 2>&1 &
timeout 25 xdotool search --sync --onlyvisible --class Xfce4-appfinder >"$OUT/launcher-window.txt"
sleep 2
capture 04-applications
wmctrl -lG >"$OUT/windows.txt"
for channel in xfce4-panel xsettings xfwm4 xfce4-desktop; do
  xfconf-query -c "$channel" -lv >"$OUT/xfconf-$channel.txt"
done
glxinfo -B >"$OUT/renderer.txt" 2>&1 || true
rpm -qa | sort >"$OUT/rpm-packages.txt"
cp /opt/raport-optional-packages.log "$OUT/optional-packages.txt"
python3 /repo/ci/validate_capture.py "$OUT" "$RESOLUTION" "$PROFILE"
