#!/usr/bin/env bash
set -Eeuo pipefail
. /etc/os-release
[[ "$ID" == fedora && "$VERSION_ID" == 45 ]] || exit 1
# Only Fedora tooling is used. This builds a private experimental remix, not an official Fedora Spin.
dnf -y install livecd-tools pykickstart python3-cairosvg python3-pynacl gnupg2
if ! dnf -y install fedora-kickstarts && ! dnf -y install spin-kickstarts; then
  # The kickstart RPM is absent in the enabled Fedora45 repos. Fetch a PINNED
  # official upstream template, never silently substitute another target distro.
  TEMPLATE_COMMIT=f3ffde6a446f7ff89d8ca3fb2417d9e4115ddd1f
  mkdir -p work/upstream-kickstarts
  git -C work/upstream-kickstarts init -q
  git -C work/upstream-kickstarts remote add origin https://pagure.io/fedora-kickstarts.git
  git -C work/upstream-kickstarts fetch --depth=1 origin "$TEMPLATE_COMMIT"
  git -C work/upstream-kickstarts checkout --detach -q FETCH_HEAD
  [[ "$(git -C work/upstream-kickstarts rev-parse HEAD)" == "$TEMPLATE_COMMIT" ]]
  OFFICIAL="$PWD/work/upstream-kickstarts/fedora-live-xfce.ks"
else
  OFFICIAL=$(find /usr/share -name fedora-live-xfce.ks -type f -print -quit)
fi
[[ -n "$OFFICIAL" ]] || { echo 'Official XFCE kickstart package was not found; refusing an invented substitute.'; exit 1; }
mkdir -p work/live-compose artifacts/live-build
cp -a "$(dirname "$OFFICIAL")" work/live-compose/kickstarts
ksflatten -c "work/live-compose/kickstarts/$(basename "$OFFICIAL")" -o work/live-compose/base-flat.ks
# Build only original RAPort source. Selected visual assets come from the existing strict importer.
STAGE="$PWD/work/live-compose/stage"
mkdir -p "$STAGE/usr/share/raport-os/"{scripts,src} "$STAGE/usr/share/xsessions" "$STAGE/usr/bin" "$STAGE/usr/share/raport-evaluation-assets" "$STAGE/etc/lightdm/lightdm.conf.d"
cp scripts/install.py scripts/generate_config.py "$STAGE/usr/share/raport-os/scripts/"
cp src/* "$STAGE/usr/share/raport-os/src/"
cp -a payload/. "$STAGE/usr/share/raport-evaluation-assets/"
# Reuse session wrappers produced by the separate native source RPM preparation.
cp work/raport-desktop-tools-0.2.1/bin/* "$STAGE/usr/bin/"
cp work/raport-desktop-tools-0.2.1/xsessions/* "$STAGE/usr/share/xsessions/"
chmod 0755 "$STAGE/usr/bin/"*
cat > "$STAGE/etc/lightdm/lightdm.conf.d/90-raport-session.conf" <<'EOF'
[Seat:*]
user-session=raport-xfce
autologin-session=raport-xfce
EOF
export RAPORT_STAGE="$STAGE"
python3 - <<'PY'
from pathlib import Path
import os,re
base=Path('work/live-compose/base-flat.ks').read_text()
# Pin all package sources to Fedora45; don't silently compose Rawhide or another release.
base=re.sub(r'^(?:repo|url)\s+.*(?:\n|$)', '', base, flags=re.M)
repos='repo --name=fedora --metalink="https://mirrors.fedoraproject.org/metalink?repo=fedora-45&arch=x86_64"\nrepo --name=updates --metalink="https://mirrors.fedoraproject.org/metalink?repo=updates-released-f45&arch=x86_64"\n'
base=repos+base
packages='''
%packages
python3-cairosvg
python3-gobject
python3-cairo
xfce4-session
xfce4-panel
xfce4-settings
xfwm4
xfdesktop
Thunar
xfce4-appfinder
xfce4-terminal
xfce4-screenshooter
wmctrl
exo
mousepad
xfce4-weather-plugin
xfce4-docklike-plugin
lightdm
lightdm-gtk
xorg-x11-server-Xorg
picom
procps-ng
fontconfig
%end
'''
stage=os.environ['RAPORT_STAGE']
post='\n%post --nochroot --erroronfail\nset -eu\ntest -n "$INSTALL_ROOT"\ncp -a '+stage+'/. "$INSTALL_ROOT"/\n%end\n'
Path('work/live-compose/raport-live.ks').write_text(base+packages+post)
PY
ksvalidator work/live-compose/raport-live.ks
mkdir -p /var/cache/raport-live
cd work/live-compose
# No input archive or personal desktop config is ever included in this compose.
livecd-creator --config=raport-live.ks --releasever=45 --fslabel=RAPort-XFCE-45 --cache=/var/cache/raport-live
