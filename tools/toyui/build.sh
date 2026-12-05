#!/usr/bin/env bash
# Rebuild the interface of Ferdi's toy look (idle4.html?look=toy): its pictures (the portraits, the icons, the items, the
# dishes: Blender renders of our own models in tools/blender/toyui_look.py's look), its skin (tools/toyui/skin.py: the
# panels, plates, buttons and bars) and the manifest the game reads (assets/toyui/ui.json).
#   tools/toyui/build.sh [RAW_DIR] [--skin-only]      (RAW_DIR default /tmp/toyui; about 15 minutes on 20 cores)
# Outputs: assets/toyui/{faces,icons,items,dishes}/*.webp and their {group}.json, assets/toyui/skin/*.webp,
# css/idle4-toy-skin.css, assets/toyui/ui.json; RAW_DIR/<group>/ the raw renders and the logs.
# The same sources give the same bytes (EEVEE renders the same pixels on this machine; the rest is numpy).
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW="${1:-/tmp/toyui}"
BL=/snap/bin/blender
mkdir -p "$RAW"
if [ "${2:-}" != --skin-only ]; then
  $BL -b --factory-startup --python-exit-code 1 -P tools/blender/toyui_faces.py -- --raw "$RAW/faces" > "$RAW/faces.log" 2>&1 &
  F=$!
  $BL -b --factory-startup --python-exit-code 1 -P tools/blender/toyui_icons.py -- --raw "$RAW/icons" > "$RAW/icons.log" 2>&1 &
  I=$!
  $BL -b --factory-startup --python-exit-code 1 -P tools/blender/toyui_kit.py -- --items "$RAW/items" --dishes "$RAW/dishes" > "$RAW/kit.log" 2>&1 &
  K=$!
  ok=1
  for p in $F $I $K; do wait $p || ok=0; done
  [ $ok = 1 ] || { grep -h -E 'Error|Traceback|line [0-9]' "$RAW"/*.log | grep -v EGL; exit 1; }
  for g in faces icons items dishes; do python3 tools/toyui/pics.py --raw "$RAW/$g" --group $g | tail -1; done
fi
python3 tools/toyui/skin.py | tail -1
python3 tools/toyui/manifest.py
