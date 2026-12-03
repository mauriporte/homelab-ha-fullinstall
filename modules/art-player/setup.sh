#!/usr/bin/env bash
# Copies the A.R.T. Player custom integration into Home Assistant's config, then restart HA.
# Usage: HA_CONFIG=/path/to/ha/config ./setup.sh   (default: $DATA_DIR/homeassistant)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cfg="${HA_CONFIG:-${DATA_DIR:?set HA_CONFIG or DATA_DIR}/homeassistant}"
mkdir -p "$cfg/custom_components"
cp -r "$here/art_player" "$cfg/custom_components/"
echo "art-player: copied to $cfg/custom_components/art_player. Restart HA, then Settings > Devices > Add integration > A.R.T. Player."
