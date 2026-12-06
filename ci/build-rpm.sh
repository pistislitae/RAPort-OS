#!/usr/bin/env bash
set -Eeuo pipefail
. /etc/os-release
[[ "$ID" == fedora && "$VERSION_ID" == 45 ]]
dnf -y install rpm-build python3 git-core
TOP="$PWD/work/rpmbuild"
mkdir -p "$TOP"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
TREE="$PWD/work/raport-desktop-tools-0.2.1"
mkdir -p "$TREE"/{scripts,src,bin,xsessions}
cp scripts/install.py scripts/generate_config.py "$TREE/scripts/"
cp src/* "$TREE/src/"
cat > "$TREE/bin/raport-setup" <<'EOF'
#!/bin/sh
exec python3 /usr/share/raport-os/scripts/install.py "$@"
EOF
cat > "$TREE/bin/raport-xfce-session" <<'EOF'
#!/bin/sh
export XDG_SESSION_TYPE=x11 GDK_BACKEND=x11 QT_QPA_PLATFORM=xcb
if [ ! -f "$HOME/.local/state/raport-os/latest" ] && [ -f /usr/share/raport-evaluation-assets/.themes/DESERT-Dark/gtk-3.0/gtk.css ]; then
  if ! /usr/bin/raport-setup install --assets /usr/share/raport-evaluation-assets --profile native; then
    echo 'RAPort first-session setup did not complete; starting ordinary XFCE without claiming success.' >&2
  fi
fi
exec startxfce4
EOF
cat > "$TREE/xsessions/raport-xfce.desktop" <<'EOF'
[Desktop Entry]
Name=RAPort OS (XFCE/X11)
Comment=Experimental Fedora XFCE appearance session; not full DesertOS parity
Exec=/usr/bin/raport-xfce-session
TryExec=/usr/bin/raport-xfce-session
Type=Application
DesktopNames=XFCE
EOF
cp LICENSE README.md "$TREE/"
tar -C work -czf "$TOP/SOURCES/raport-desktop-tools-0.2.1.tar.gz" raport-desktop-tools-0.2.1
cat > "$TOP/SPECS/raport-desktop-tools.spec" <<'EOF'
Name: raport-desktop-tools
Version: 0.2.1
Release: 1%{?dist}
Summary: Experimental per-user XFCE appearance tooling for Fedora 45
License: MIT
URL: https://github.com/pistislitae/RAPort-OS
Source0: %{name}-%{version}.tar.gz
BuildArch: noarch
Requires: python3
Requires: python3-cairosvg
Requires: python3-gobject
Requires: xfce4-session
Requires: xfce4-panel
Requires: xfce4-settings
Requires: xfwm4
Requires: xfdesktop
Requires: Thunar
Requires: picom
Requires: procps-ng
Requires: fontconfig
Requires: wmctrl
Requires: exo
Requires: mousepad
Requires: xfce4-appfinder
Requires: xfce4-terminal
Requires: xfce4-screenshooter
Requires: python3-cairo

%description
Original RAPort configuration generator, rollback-capable per-user installer,
and XFCE/X11 session wrapper. No Ubuntu binaries, private audit inputs,
credentials or third-party theme/font bundles are distributed in this RPM.
Assets must be supplied separately. Not a complete DesertOS port.

%prep
%autosetup

%build
# Python and shell sources; no prebuilt upstream ELF is used.

%install
mkdir -p %{buildroot}%{_datadir}/raport-os/scripts %{buildroot}%{_datadir}/raport-os/src
install -m 0644 scripts/*.py %{buildroot}%{_datadir}/raport-os/scripts/
install -m 0644 src/* %{buildroot}%{_datadir}/raport-os/src/
mkdir -p %{buildroot}%{_bindir} %{buildroot}%{_datadir}/xsessions
install -m 0755 bin/* %{buildroot}%{_bindir}/
install -m 0644 xsessions/* %{buildroot}%{_datadir}/xsessions/

%files
%license LICENSE
%doc README.md
%{_bindir}/raport-setup
%{_bindir}/raport-xfce-session
%{_datadir}/raport-os/
%{_datadir}/xsessions/raport-xfce.desktop

%changelog
* Sun Dec 06 2026 RAPort OS project - 0.2.1-1
- Package original tooling without private or unverified third-party payloads.
EOF
rpmbuild --define "_topdir $TOP" -ba "$TOP/SPECS/raport-desktop-tools.spec"
mkdir -p artifacts/fedora-rpm
cp "$TOP"/RPMS/noarch/*.rpm "$TOP"/SRPMS/*.rpm artifacts/fedora-rpm/
dnf -y install artifacts/fedora-rpm/*.noarch.rpm
rpm -V raport-desktop-tools
rpm -ql raport-desktop-tools > artifacts/fedora-rpm/installed-files.txt
cp /etc/os-release artifacts/fedora-rpm/os-release.txt
(cd artifacts/fedora-rpm && sha256sum *.rpm > SHA256SUMS)
printf '%s\n' '{"target":"Fedora45","rpm_build":true,"rpm_install":true,"rpm_verify":true,"contains_third_party_assets":false,"contains_ubuntu_elf":false,"complete_desertos_parity":false,"signed_release":false}' > artifacts/fedora-rpm/build-result.json
