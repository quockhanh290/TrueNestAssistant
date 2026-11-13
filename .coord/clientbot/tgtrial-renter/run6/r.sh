#!/bin/bash
# retry wrapper for locked telethon session
cd /d/TrueNest/TrueNestAssistant/.coord/clientbot/tgtrial-renter
for i in 1 2 3 4 5 6; do
  out=$(python "$@" 2>&1); rc=$?
  if echo "$out" | grep -q "database is locked"; then python -c "import time;time.sleep(4)"; continue; fi
  echo "$out"; exit $rc
done
echo "$out" | tail -3
