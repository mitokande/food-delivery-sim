#!/usr/bin/env bash
# Rebuild the toy-diner garage kit of Ferdi's (idle4.html?look=toy: the couriers' motors, Victor's food truck, the tour
# van, the mailbox, the tip, the dust puff, the scaffolding's pieces), check it, and render its contact sheet.
#   tools/blender/garage_build.sh [RAW_DIR]        (RAW_DIR default /tmp/fds-garage)
# Outputs: assets/models/garage.glb; RAW_DIR/garage-sheet.png (+ RAW_DIR/cells, stats.json, check.json, logs).
# Fails (exit 1) when the build or the kit check (tools/blender/diner_check.py --kit garage, which also seats the courier
# from people.glb on every motor) fails.
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW="${1:-/tmp/fds-garage}"
BL=/snap/bin/blender
mkdir -p "$RAW/cells"
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/garage.py -- --out assets/models/garage.glb \
  --report "$RAW/stats.json" > "$RAW/build.log" 2>&1 || { grep -E 'Error|Traceback|line [0-9]' "$RAW/build.log"; exit 1; }
grep -E 'STAT|WROTE' "$RAW/build.log"
ok=0
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/diner_check.py -- --glb assets/models/garage.glb \
  --kit garage --json "$RAW/check.json" > "$RAW/check.log" 2>&1 && ok=1
grep -E '^CHK|^name |^[a-z_0-9]+ +[0-9-]|^RIDER|ALL OK|PROBLEMS|^  ' "$RAW/check.log" || true
SETS=(motor_rustbucket,motor_zippy,motor_vespetta motor_volt,motor_viper,mailbox food_truck,tip tour_van,puff,scaffold_post,scaffold_tube)
for g in "${SETS[@]}"; do
  $BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/garage.glb --kit garage \
    --out "$RAW/cells" --only "$g" > "$RAW/render-${g%%,*}.log" 2>&1 &
done
wait
grep -h -E 'Error|Traceback' "$RAW"/render-*.log | grep -v EGL || true
python3 tools/blender/diner_sheet.py --raw "$RAW" --kit garage
[ "$ok" = 1 ] || { echo 'KIT CHECK FAILED (see above)'; exit 1; }
