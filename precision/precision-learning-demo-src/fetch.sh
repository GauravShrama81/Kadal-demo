#!/usr/bin/env bash
# Pull the demo's content from a running dev server (pnpm dev on :3747) into ./data, then run:
#   python3 build.py "../precision-learning-student-demo.html"
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p data; cd data
H=http://localhost:3747
e(){ python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=''))" "$1"; }
for p in prog-0850429d prog-b82c7911; do curl -sf "$H/api/learn/path?program=$p" > path-$p.json; done
L(){ curl -sf "$H/api/lessons/$(e "$2")?as=learner" > "$1.json"; }
L cell-l1 'lesson:grade-9-cell-biology--cell-types-and-organelles:standard:9f41a91a'
L cell-l2 'lesson:grade-9-cell-biology--membrane-selectivity:standard:985d42fe'
L cell-l3 'lesson:assessment-prog-0850429d-as-module-cell-structures'
L cell-pl3 'lesson:grade-7-cell-biology--organelles-and-functions:remediate:be7085ec'
L cell-pl 'lesson:grade-7-cell-biology--organelles-and-functions:remediate:dee55ed9'
L mkt-l1 'lesson:principles-of-marketing-course--marketing-concept-and-value:standard:67d787d5'
L mkt-l2 'lesson:assessment-prog-b82c7911-as-module-marketing-fundamentals'
L mkt-pl 'lesson:principles-of-marketing-course--marketing-concept-and-value:remediate:480df6c2'
L mkt-pl2 'lesson:principles-of-marketing-course--marketing-concept-and-value:remediate:8612198b'
# Real "made for you" lessons, one per Precision Learning experience (plain GET, no ?as=learner)
R(){ curl -sf "$H/api/lessons/$(e "lesson:$1:remediate:$2")" > "r-$2.json"; }
C=grade-7-cell-biology--organelles-and-functions; M=principles-of-marketing-course--marketing-concept-and-value
for id in 415e0f56 22381b6e 7e996646 030172fa; do R $C $id; done
for id in e933ee64 192b6bde 5072ce14; do R $M $id; done
# Practice scenarios (MongoDB on :27027 via the compose container)
docker exec program-precision-mongo-1 mongosh precision --quiet --eval "db.practice_scenarios.find({_id:{\$in:['practice:concept:$C','practice:concept:$M']}}).forEach(d=>{delete d.createdAt; print(JSON.stringify(d))})" > practice.jsonl
# The two simulations are authored for the demo: copy them in
cp ../authored/sim-cell2.html ../authored/sim-mkt.html .
# The old generated simulation (no longer used by build.py)
LOOK=$(python3 -c "
import json,base64
t={'page':'#FFFFFF','surface':'#FFFFFF','panel':'#F7F8F9','line':'#DCDFE4','line-2':'#C1C7D0','ink':'#172B4D','ink-2':'#44546F','ink-3':'#626F86','accent':'#0C66E4','accent-strong':'#0055CC','accent-soft':'#E9F2FF','ok':'#1A7550','ok-bg':'#DCFFF1','warn':'#A54800','warn-bg':'#FFF7D6','bad':'#C9372C','bad-bg':'#FFECEB','mut-bg':'#F1F2F4','font':'ui-sans-serif, -apple-system, BlinkMacSystemFont, \"Segoe UI\", Ubuntu, \"Helvetica Neue\", sans-serif','dark':False}
print(base64.b64encode(json.dumps(t).encode()).decode().replace('+','-').replace('/','_').rstrip('='))")
curl -sf "$H/sim/$(e 'lesson:grade-7-cell-biology--organelles-and-functions:remediate:be7085ec-sim')?look=$LOOK" > sim-cell.html
# Every picture the lessons use, as JPEG
for f in *.json; do grep -o '/api/media/img-[a-z0-9-]*' "$f" || true; done | sort -u | while read -r u; do
  id=${u##*/}; curl -sf "$H$u" -o "$id"; sips -s format jpeg -s formatOptions 78 -Z 1200 "$id" --out "$id.jpg" >/dev/null; rm "$id"
done
