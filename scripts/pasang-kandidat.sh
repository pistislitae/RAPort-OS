#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
# Ordinary user only. DNF gets normal PolicyKit auth and shows transaction prompts.
exec python3 scripts/laptop_installer.py install --features all "$@"
