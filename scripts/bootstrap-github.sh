#!/usr/bin/env bash
# Run on YOUR computer. No PAT argument, no credentials stored in the project.
set -Eeuo pipefail
cd "$(dirname "$0")/.."
command -v gh >/dev/null || { echo 'Install GitHub CLI first: https://cli.github.com/'; exit 1; }
command -v git >/dev/null || { echo 'Install git first'; exit 1; }
if ! gh auth status >/dev/null 2>&1; then
  gh auth login --web --git-protocol https --scopes repo,workflow
fi
gh auth setup-git
OWNER="$(gh api user --jq .login)"
REPO="$OWNER/RAPort-OS"
if gh repo view "$REPO" >/dev/null 2>&1; then
  echo "Repository $REPO already exists. Refusing to overwrite it."
  exit 1
fi
[[ ! -d .git ]] || { echo 'Existing .git detected; review and push manually.'; exit 1; }
git init -b main
# Repository-local identity only; never change the user's global Git identity.
git config user.name "$OWNER"
git config user.email "$OWNER@users.noreply.github.com"
git add .github ci scripts src docs tests README.md LICENSE .gitignore .dockerignore sources.lock.json
git commit -m 'Prepare Fedora 45 XFCE Desert-inspired port and Actions validation'
gh repo create RAPort-OS --public --description 'RAPort OS: Fedora 45 XFCE appearance port and visual CI' --source . --remote origin --push
# Push triggers static checks. Explicit dispatch starts private source import and desktop runs.
gh workflow run fedora-visual.yml --repo "$REPO" --ref main
echo "Repository: https://github.com/$REPO"
echo "Watch Actions: gh run list --repo $REPO"
echo 'Run audit-upstream.yml separately if you approve the ~3.3 GB upstream ISO download.'
