#!/usr/bin/env bash
set -Eeuo pipefail
mkdir -p artifacts/addons-evidence
id raportaddons >/dev/null 2>&1 || useradd -m raportaddons
chown raportaddons:raportaddons artifacts/addons-evidence artifacts/fedora45-addons
runuser -u raportaddons -- env PROJECT="$PWD" dbus-run-session -- bash -c '
set -Eeuo pipefail
export XDG_RUNTIME_DIR="$(mktemp -d)" XDG_SESSION_TYPE=x11 GDK_BACKEND=x11 DISPLAY=:98
chmod 0700 "$XDG_RUNTIME_DIR"
Xvfb :98 -screen 0 1280x720x24 -nolisten tcp > "$PROJECT/artifacts/addons-evidence/xvfb.log" 2>&1 &
xpid=$!
trap '\''kill "$xpid" 2>/dev/null || true; rm -rf "$XDG_RUNTIME_DIR"'\'' EXIT
python3 "$PROJECT/ci/test_addons_runtime.py"
'
cp artifacts/addons-evidence/runtime-result.json artifacts/fedora45-addons/
