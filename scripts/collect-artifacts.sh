#!/usr/bin/env bash
set -Eeuo pipefail
[[ $# == 2 ]] || { echo "Usage: $0 OWNER/RAPort-OS RUN_ID"; exit 2; }
REPO="$1" RUN="$2"
[[ "$REPO" =~ ^[A-Za-z0-9_.-]+/RAPort-OS$ && "$RUN" =~ ^[0-9]+$ ]] || exit 2
DEST="artifacts/run-$RUN"
mkdir -p "$DEST"
gh run view "$RUN" --repo "$REPO" --json conclusion,status,url > "$DEST/run.json"
gh run download "$RUN" --repo "$REPO" --dir "$DEST"
echo "Downloaded artifacts to $DEST. Upload screenshot/result artifacts to Arena for review."
