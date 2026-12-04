#!/usr/bin/env bash
# Rebuild the toy-diner back rooms' kit of Ferdi's (idle4.html?look=toy: the office, the staff room, the terrace and the
# courier bay), check it, and render its contact sheet.
#   tools/blender/rooms_build.sh [RAW_DIR]        (RAW_DIR default /tmp/fds-rooms)
# Outputs: assets/models/rooms.glb; RAW_DIR/rooms-sheet.png (+ RAW_DIR/cells, stats.json, check.json, logs).
# Fails (exit 1) when the build or the kit check (tools/blender/diner_check.py --kit rooms) fails.
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW="${1:-/tmp/fds-rooms}"
BL=/snap/bin/blender
mkdir -p "$RAW/cells"
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/rooms.py -- --out assets/models/rooms.glb \
  --report "$RAW/stats.json" > "$RAW/build.log" 2>&1 || { grep -E 'Error|Traceback|line [0-9]' "$RAW/build.log"; exit 1; }
grep -E 'STAT|WROTE' "$RAW/build.log"
ok=0
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/diner_check.py -- --glb assets/models/rooms.glb \
  --kit rooms --json "$RAW/check.json" > "$RAW/check.log" 2>&1 && ok=1
grep -E '^CHK|^name |^[a-z_0-9]+ +[0-9-]|ALL OK|PROBLEMS|^  ' "$RAW/check.log" || true
SETS=(desk_sheet,office_desk,desk_chair,bookcase,bookcase_full portrait_frame,safe,floor_lamp,rug_oval_2,rug_oval_3
      rug_oval_4,rug_oval_5,armchair,low_table,tv_console locker,locker_3,table_wood,table_wood_4,chair_bistro
      chair_bistro_2,chair_bistro_3,mug,coffee_machine,coat_rack_uniforms rug_staff,tv_cabinet,parasol,parasol_3,hedge
      hedge_flowers,light_post,string_lights,delivery_sign,app_stand tyres,tool_chest,coat_rack_helmets,hazard_stripe)
for g in "${SETS[@]}"; do
  $BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/rooms.glb --kit rooms \
    --out "$RAW/cells" --only "$g" > "$RAW/render-${g%%,*}.log" 2>&1 &
done
$BL -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/rooms.glb --kit rooms \
  --out "$RAW/cells" --sets > "$RAW/render-sets.log" 2>&1 &
wait
grep -h -E 'Error|Traceback' "$RAW"/render-*.log | grep -v EGL || true
python3 tools/blender/diner_sheet.py --raw "$RAW" --kit rooms
[ "$ok" = 1 ] || { echo 'KIT CHECK FAILED (see above)'; exit 1; }
