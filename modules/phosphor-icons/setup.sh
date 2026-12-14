#!/usr/bin/env bash
# Puts the Phosphor Light icons and their loader in Home Assistant's www folder.
# Usage: HA_CONFIG=/path/to/ha/config ./setup.sh   (default: $DATA_DIR/homeassistant)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cfg="${HA_CONFIG:-${DATA_DIR:?set HA_CONFIG or DATA_DIR}/homeassistant}"
version="2.1.1"  # @phosphor-icons/core, pinned
dest="$cfg/www/phosphor-light"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT

curl -fsSL "https://registry.npmjs.org/@phosphor-icons/core/-/core-$version.tgz" | tar -xz -C "$tmp"
mkdir -p "$dest"
cp "$tmp"/package/assets/light/*.svg "$dest/"
cp "$tmp"/package/LICENSE "$dest/LICENSE" 2>/dev/null || true
# icons.json: the names for HA's icon picker (house-light.svg -> "house")
(cd "$dest" && find . -maxdepth 1 -name '*-light.svg' -printf '%f
' | sort | sed 's/-light\.svg$//' | sed 's/.*/"&"/' | paste -sd, | sed 's/^/[/;s/$/]/') > "$dest/icons.json"
cp "$here/phosphor-light-icons.js" "$dest/"  # inside its own folder: Spook skips folders that hold frontend code
echo "phosphor-icons: $(find "$dest" -maxdepth 1 -name '*.svg' | wc -l) icons in $dest"
echo "Add /local/phosphor-light/phosphor-light-icons.js as a dashboard resource (JavaScript module), then use icon: phl:<name>"
