#!/usr/bin/env bash
# Rebuild the people of Ferdi's toy look (idle4.html?look=toy: the parts, the rig and its clips) and check them.
#   tools/blender/people_build.sh [RAW_DIR]        (RAW_DIR default /tmp/fds-people)
# Outputs: assets/models/people.glb; RAW_DIR/stats.json, check.json, logs. About 2 minutes.
# Fails (exit 1) when the build or the kit check (tools/blender/people_check.py) fails.
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW="${1:-/tmp/fds-people}"
BL=/snap/bin/blender
mkdir -p "$RAW"
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/people.py -- --out assets/models/people.glb \
  --report "$RAW/stats.json" > "$RAW/build.log" 2>&1 || { grep -E 'Error|Traceback|line [0-9]' "$RAW/build.log"; exit 1; }
grep -E 'STAT|RIG|WROTE' "$RAW/build.log"
ok=0
$BL -b --factory-startup --python-exit-code 1 -P tools/blender/people_check.py -- --glb assets/models/people.glb \
  --json "$RAW/check.json" > "$RAW/check.log" 2>&1 && ok=1
grep -E '^CHK|ALL OK|PROBLEMS|^  ' "$RAW/check.log" || true
[ "$ok" = 1 ] || { echo 'PEOPLE CHECK FAILED (see above)'; exit 1; }
