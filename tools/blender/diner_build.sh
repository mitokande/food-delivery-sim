#!/usr/bin/env bash
# Rebuild the toy-diner furniture kit of Ferdi's (idle4.html?look=toy), check it, and render its contact sheet.
#   tools/blender/diner_build.sh [RAW_DIR]        (RAW_DIR default /tmp/fds-diner)
# Outputs: assets/models/diner.glb; RAW_DIR/diner-sheet.png (+ RAW_DIR/cells, stats.json, check.json, logs).
# Fails (exit 1) when the build or the kit check (tools/blender/diner_check.py) fails.
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW="${1:-/tmp/fds-diner}"
BL=/snap/bin/blender
mkdir -p "$RAW/cells"
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/diner.py -- --out assets/models/diner.glb \
  --report "$RAW/stats.json" > "$RAW/build.log" 2>&1 || { grep -E 'Error|Traceback|line [0-9]' "$RAW/build.log"; exit 1; }
grep -E 'STAT|WROTE' "$RAW/build.log"
ok=0
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/diner_check.py -- --glb assets/models/diner.glb \
  --json "$RAW/check.json" > "$RAW/check.log" 2>&1 && ok=1
grep -E '^CHK|^name |^[a-z_0-9]+ +[0-9-]|ALL OK|PROBLEMS|^  ' "$RAW/check.log" || true
SETS=(table_round,chair_diner_1,chair_diner_2 chair_diner_3,chair_diner_4,table_setting
      plant_pot,plant_pot_flowers,pendant_lamp picture_large,picture_medium,picture_small,waiter_station)
for g in "${SETS[@]}"; do
  $BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/diner.glb --out "$RAW/cells" \
    --only "$g" > "$RAW/render-${g%%,*}.log" 2>&1 &
done
$BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/diner.glb --out "$RAW/cells" --sets \
  > "$RAW/render-sets.log" 2>&1 &
wait
grep -h -E 'Error|Traceback' "$RAW"/render-*.log | grep -v EGL || true
python3 tools/blender/diner_sheet.py --raw "$RAW"
[ "$ok" = 1 ] || { echo 'KIT CHECK FAILED (see above)'; exit 1; }
