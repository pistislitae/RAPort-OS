#!/usr/bin/env bash
set -euo pipefail
umask 0022
if [ "${EUID:-$(id -u)}" -eq 0 ]; then
  echo "ERROR: Jalankan sebagai pengguna desktop biasa (TANPA sudo): bash scripts/jalankan-installer-gui.sh" >&2
  exit 2
fi
unset PYTHONHOME PYTHONPATH PYTHONUSERBASE
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
exec /usr/bin/python3 scripts/desert_installer_gui.py "$@"
