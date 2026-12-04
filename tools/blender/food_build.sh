#!/usr/bin/env bash
# Rebuild the toy-diner food kit of Ferdi's (idle4.html?look=toy: every dish plated, the dirty plate, the delivery bag,
# the food on the stations, the dish sign), check it, render its contact sheet, and render the dish pictures from it.
#   tools/blender/food_build.sh [RAW_DIR]        (RAW_DIR default /tmp/fds-meals)
# Outputs: assets/models/meals.glb; assets/toylook/sign-<dish>.webp, icon-<dish>.webp, icon-bag.webp, food.json;
# RAW_DIR/meals-sheet.png, RAW_DIR/pictures.png (+ RAW_DIR/cells, pics, stats.json, check.json, logs).
# Fails (exit 1) when the build or the kit check (tools/blender/diner_check.py --kit meals, which also sets the food on
# its stations from kitchen.glb and in the hands of people.glb's carriers) fails.
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW="${1:-/tmp/fds-meals}"
BL=/snap/bin/blender
mkdir -p "$RAW/cells" "$RAW/pics"
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/food.py -- --out assets/models/meals.glb \
  --report "$RAW/stats.json" > "$RAW/build.log" 2>&1 || { grep -E 'Error|Traceback|line [0-9]' "$RAW/build.log"; exit 1; }
grep -E 'STAT|WROTE' "$RAW/build.log"
ok=0
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/diner_check.py -- --glb assets/models/meals.glb \
  --kit meals --json "$RAW/check.json" > "$RAW/check.log" 2>&1 && ok=1
grep -E '^CHK|^name |^[a-z_0-9]+ +[0-9-]|^PREP|^CARRY|^EAT|ALL OK|PROBLEMS|^  ' "$RAW/check.log" || true
# the pictures: the dishes and the bag built with three times the sides (the same code), rendered with one camera
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/food.py -- --fine 3 --out "$RAW/pics/fine.glb" \
  --only dish_burger,dish_hotdog,dish_doner,dish_pizza,dish_noodle,dish_fish,dish_sushi,dish_icecream,bag > "$RAW/pics/build.log" 2>&1 \
  || { grep -E 'Error|Traceback|line [0-9]' "$RAW/pics/build.log"; exit 1; }
$BL -b --factory-startup -P tools/blender/diner_render.py -- --glb "$RAW/pics/fine.glb" --kit meals --pictures "$RAW/pics" \
  > "$RAW/pics/render.log" 2>&1 &
SETS=(dish_burger,dish_hotdog,dish_doner,dish_pizza,dish_noodle dish_fish,dish_sushi,dish_icecream,dish_dirty,bag,dish_sign
      prep_burger,prep_hotdog,prep_doner,prep_pizza prep_noodle,prep_fish,prep_sushi,prep_icecream)
for g in "${SETS[@]}"; do
  $BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/meals.glb --kit meals \
    --out "$RAW/cells" --only "$g" > "$RAW/render-${g%%,*}.log" 2>&1 &
done
wait
grep -h -E 'Error|Traceback' "$RAW"/render-*.log "$RAW/pics/render.log" | grep -v EGL || true
python3 tools/blender/diner_sheet.py --raw "$RAW" --kit meals
python3 tools/blender/food_post.py --raw "$RAW/pics" --sheet "$RAW/pictures.png"
[ "$ok" = 1 ] || { echo 'KIT CHECK FAILED (see above)'; exit 1; }
