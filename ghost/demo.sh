#!/bin/sh
# Live demo with readable users: Alice Parker (writer, staff A) and Maya Chen (subscriber, member M).
#   ./demo.sh setup   fresh Ghost + demo users; prints the admin login and Alice's bio value
#   (now delete Alice in Ghost admin: Settings > Staff > Alice Parker > ... > Delete user)
#   ./demo.sh check   scans every layer and shows how much of Alice's data Ghost still holds
#   ./demo.sh backup  prints Alice's profile (incl. password hash) from the hidden backup file Ghost keeps
#   ./demo.sh photo   prints the public URLs of Alice's profile and cover photo
set -e
cd "$(dirname "$0")"
OUT=results/demo
REG=$OUT/registry.json

case "$1" in
setup)
  mkdir -p "$OUT"
  harness/reset.sh
  DEMO_NAMES=1 python3 workload/run_workload.py populate "$REG"
  echo
  echo "Ghost admin: http://localhost:2368/ghost   login: owner@example.com / tq8-Vexl-ruby-Zoom-41"
  ;;
check)
  # Alice was deleted in the browser, so record that in the registry for the report.
  python3 -c "import json,sys; r=json.load(open(sys.argv[1])); r['deleted']=['a']; json.dump(r, open(sys.argv[1],'w'), indent=2)" "$REG"
  python3 scanner/scan.py "$REG" after-delete "$OUT/scan.json" >/dev/null 2>&1 || { echo "scan failed: run python3 scanner/scan.py $REG after-delete $OUT/scan.json"; exit 1; }
  python3 scanner/report.py "$REG" "$OUT/scan.json" | grep -E "^Held by|still observable" | sed 's/^/  /'
  echo
  echo "Next: ./demo.sh backup   and   ./demo.sh photo"
  ;;
backup)
  # Alice's profile as it sits in the backup file Ghost wrote when she was deleted.
  python3 -c "import json,glob; [print(f, *[u[k] for k in ('name','email','password','bio','location','website')], sep=chr(10)) for f in glob.glob('harness/state/content/data/*.json') for u in json.load(open(f))['data']['users'] if u['name']=='Alice Parker']"
  ;;
photo)
  # Public URLs of Alice's uploaded profile and cover photos, with the HTTP status Ghost
  # returns right now (200 = still served). ?v=... skips any copy the browser cached earlier.
  V=$(date +%s)
  for U in $(python3 -c "import json,sys; print(*json.load(open(sys.argv[1]))['extra']['images'][:2])" "$REG"); do
    echo "$(curl -s -o /dev/null -w '%{http_code}' "$U")  $U?v=$V"
  done
  FIRST=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['extra']['images'][0])" "$REG")
  if command -v open >/dev/null 2>&1; then open "$FIRST?v=$V"; fi   # macOS: show the photo in the browser
  ;;
*)
  sed -n 2,7p "$0"; exit 1 ;;
esac
