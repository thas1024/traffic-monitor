#!/usr/bin/env bash
# Run from the repository root with an empty destination.
set -euo pipefail
app=${1:-build/app}

checkout() {
  local dest=$1 repo=$2 commit=$3
  mkdir -p "$(dirname "$dest")"
  mkdir "$dest"
  git -C "$dest" init -q
  git -C "$dest" fetch --depth=1 --no-tags "https://github.com/$repo.git" "$commit"
  git -C "$dest" -c core.autocrlf=false checkout --detach "$commit"
}

# apply_rebrand.py matches source text and file paths from these revisions.
checkout "$app" clash-verge-rev/clash-verge-rev ed1ec332e16afa6fbae03cda5cd821afe263abaa
checkout "$app/vendor/mihomo" MetaCubeX/mihomo af0c8cd6fe314e01cad8bb6bfbe3df717262a1a0
checkout "$app/vendor/clash-verge-service-ipc" clash-verge-rev/clash-verge-service-ipc a9fc7314802ded05fef1a5e3e6860365983ac64e
python scripts/apply_rebrand.py "$app"
python scripts/build_icons.py "$app"
