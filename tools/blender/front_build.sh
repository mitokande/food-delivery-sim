#!/usr/bin/env bash
# Rebuild the toy-diner front-of-house kit of Ferdi's (idle4.html?look=toy: the entrance and the cashier), check it,
# and render its contact sheet.
#   tools/blender/front_build.sh [RAW_DIR]        (RAW_DIR default /tmp/fds-front)
# Outputs: assets/models/front.glb; RAW_DIR/front-sheet.png (+ RAW_DIR/cells, stats.json, check.json, logs).
# Fails (exit 1) when the build or the kit check (tools/blender/diner_check.py --kit front) fails.
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW="${1:-/tmp/fds-front}"
BL=/snap/bin/blender
mkdir -p "$RAW/cells"
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/front.py -- --out assets/models/front.glb \
  --report "$RAW/stats.json" > "$RAW/build.log" 2>&1 || { grep -E 'Error|Traceback|line [0-9]' "$RAW/build.log"; exit 1; }
grep -E 'STAT|WROTE' "$RAW/build.log"
ok=0
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/diner_check.py -- --glb assets/models/front.glb \
  --kit front --json "$RAW/check.json" > "$RAW/check.log" 2>&1 && ok=1
grep -E '^CHK|^name |^[a-z_0-9]+ +[0-9-]|ALL OK|PROBLEMS|^  ' "$RAW/check.log" || true
SETS=(bench,bench_cushions,host_stand,host_stand_3,rug rug_stripes,menu_stand,menu_board,plant_flowers_pink,plant_flowers_yellow
      plant_flowers_white,plant_flowers_red,plant_flowers_blue,cash_counter,cash_counter_3
      cash_counter_end,register,condiments,cake_case,cake cake_birthday,cake_dome,queue_post,queue_post_3)
for g in "${SETS[@]}"; do
  $BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/front.glb --kit front \
    --out "$RAW/cells" --only "$g" > "$RAW/render-${g%%,*}.log" 2>&1 &
done
$BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/front.glb --kit front \
  --out "$RAW/cells" --sets > "$RAW/render-sets.log" 2>&1 &
wait
grep -h -E 'Error|Traceback' "$RAW"/render-*.log | grep -v EGL || true
python3 tools/blender/diner_sheet.py --raw "$RAW" --kit front
[ "$ok" = 1 ] || { echo 'KIT CHECK FAILED (see above)'; exit 1; }
