#!/usr/bin/env bash
set -Eeuo pipefail
. /etc/os-release
[[ "$ID" == fedora && "$VERSION_ID" == 45 ]] || exit 1
# Fedora45's maintained Spin definitions use KIWI, not the retired kickstart repo.
# Pinned official f45 release branch; no alternate distro/release fallback.
dnf -y install kiwi kiwi-systemdeps distribution-gpg-keys python3-cairosvg python3-pynacl gnupg2
UPSTREAM_COMMIT=daf359394913068f4fc18a8b7aafc404caeb8257
DESC="$PWD/work/live-compose/kiwi-description"
mkdir -p "$DESC" artifacts/live-build
git -C "$DESC" init -q
git -C "$DESC" remote add origin https://forge.fedoraproject.org/releng/kiwi-descriptions.git
git -C "$DESC" fetch --depth=1 origin f45
git -C "$DESC" checkout --detach -q "$UPSTREAM_COMMIT"
[[ "$(git -C "$DESC" rev-parse HEAD)" == "$UPSTREAM_COMMIT" ]]
export RAPORT_KIWI_DESC="$DESC"
python3 - <<'PY'
from pathlib import Path
import os,xml.etree.ElementTree as E
root=Path(os.environ['RAPORT_KIWI_DESC'])
p=root/'Fedora.kiwi';tree=E.parse(p);image=tree.getroot()
if image.findtext('preferences/release-version')!='45':
    raise RuntimeError('Pinned official KIWI definition is not Fedora45')
extra=E.SubElement(image,'packages',{'type':'image','profiles':'Xfce-Desktop'})
for name in ['python3-cairosvg','python3-gobject','python3-cairo','xfce4-session','xfce4-panel','xfce4-settings','xfwm4','xfdesktop','Thunar','xfce4-appfinder','xfce4-terminal','xfce4-screenshooter','wmctrl','exo','mousepad','xfce4-weather-plugin','xfce4-docklike-plugin','lightdm','lightdm-gtk','xorg-x11-server-Xorg','picom','procps-ng','fontconfig']:
    E.SubElement(extra,'package',{'name':name})
tree.write(p,encoding='UTF-8',xml_declaration=True)
# Preserve upstream GPL script and insert a short, documented remix hook before final exit.
config=root/'config.sh';text=config.read_text();position=text.rfind('\nexit 0')
if position<0:raise RuntimeError('Official config hook layout changed; refusing a blind patch')
hook='''
# RAPort private-evaluation remix hook. No personal audit or Ubuntu helper is imported.
if [[ "$kiwi_profiles" == *"Xfce"* ]]; then
  if [ -f /usr/share/xsessions/xfce.desktop ]; then
    sed -i 's|^Exec=.*|Exec=/usr/bin/raport-xfce-session|' /usr/share/xsessions/xfce.desktop
  fi
fi
'''
config.write_text(text[:position]+hook+text[position:])
PY
STAGE="$DESC/root"
mkdir -p "$STAGE/usr/share/raport-os/"{scripts,src} "$STAGE/usr/share/xsessions" "$STAGE/usr/bin" "$STAGE/usr/share/raport-evaluation-assets"
cp scripts/install.py scripts/generate_config.py "$STAGE/usr/share/raport-os/scripts/"
cp src/* "$STAGE/usr/share/raport-os/src/"
cp -a payload/. "$STAGE/usr/share/raport-evaluation-assets/"
cp work/raport-desktop-tools-0.2.1/bin/* "$STAGE/usr/bin/"
cp work/raport-desktop-tools-0.2.1/xsessions/* "$STAGE/usr/share/xsessions/"
chmod 0755 "$STAGE/usr/bin/"*
# Original f45 Xfce-Live profile supplies the installer, livesys, UEFI boot, release
# identity and native package groups. Only clean RAPort tooling/assets are overlaid.
OUTPUT=/var/tmp/raport-fedora45
(cd "$DESC" && ./kiwi-build --kiwi-file=Fedora.kiwi --image-type=iso --image-profile=Xfce-Live --output-dir "$OUTPUT")
mapfile -t ISOS < <(find "$OUTPUT-build" -maxdepth 1 -type f -name '*.iso')
[[ "${#ISOS[@]}" == 1 ]] || { echo 'KIWI did not produce exactly one candidate ISO.'; exit 1; }
ln -s "${ISOS[0]}" work/live-compose/RAPort-XFCE-45-evaluation.iso
