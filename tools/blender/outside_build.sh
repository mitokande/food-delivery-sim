#!/usr/bin/env bash
# Rebuild the toy-diner surroundings' kit of Ferdi's (idle4.html?look=toy: the neighbours, the street, the alley and the
# ruins' junk), check it, and render its contact sheet.
#   tools/blender/outside_build.sh [RAW_DIR]        (RAW_DIR default /tmp/fds-outside)
# Outputs: assets/models/outside.glb; RAW_DIR/outside-sheet.png (+ RAW_DIR/cells, stats.json, check.json, logs).
# Fails (exit 1) when the build or the kit check (tools/blender/diner_check.py --kit outside) fails.
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW="${1:-/tmp/fds-outside}"
BL=/snap/bin/blender
mkdir -p "$RAW/cells"
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/outside.py -- --out assets/models/outside.glb \
  --report "$RAW/stats.json" > "$RAW/build.log" 2>&1 || { grep -E 'Error|Traceback|line [0-9]' "$RAW/build.log"; exit 1; }
grep -E 'STAT|WROTE' "$RAW/build.log"
ok=0
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/diner_check.py -- --glb assets/models/outside.glb \
  --kit outside --json "$RAW/check.json" > "$RAW/check.log" 2>&1 && ok=1
grep -E '^CHK|^name |^[a-z_0-9]+ +[0-9-]|ALL OK|PROBLEMS|^  ' "$RAW/check.log" || true
SETS=(block_1,block_2,block_3,block_4 block_5,block_6,block_7 tree,tree_round,tree_slim,street_lamp,curb,lane_dash
      manhole,hydrant,bench_street,bin_street,bike_rack,deli_planter garden_wall,car,car_2,parking_sign,low_wall,low_wall_end
      dumpster,junk_plank,junk_plank_2,junk_crate,junk_box,junk_box_open junk_heap,junk_weeds,junk_tape)
for g in "${SETS[@]}"; do
  $BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/outside.glb --kit outside \
    --out "$RAW/cells" --only "$g" > "$RAW/render-${g%%,*}.log" 2>&1 &
done
$BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/outside.glb --kit outside \
  --out "$RAW/cells" --sets > "$RAW/render-sets.log" 2>&1 &
wait
grep -h -E 'Error|Traceback' "$RAW"/render-*.log | grep -v EGL || true
python3 tools/blender/diner_sheet.py --raw "$RAW" --kit outside
[ "$ok" = 1 ] || { echo 'KIT CHECK FAILED (see above)'; exit 1; }
