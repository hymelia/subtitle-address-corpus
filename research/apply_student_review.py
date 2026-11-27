"""Validate and optionally apply a student's completed 50-row review worksheet."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("worksheet",type=Path)
parser.add_argument("--write",action="store_true")
args=parser.parse_args()
def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as file:
        return list(csv.DictReader(file))
data=ROOT/"data"
rows=json.loads((data/"corpus.json").read_text(encoding="utf-8"))
manifest=json.loads((data/"manifest.json").read_text(encoding="utf-8"))
indexed={r["id"]:r for r in rows}
schedule=set(manifest["review_ids"])
checked=read_csv(args.worksheet)
if {r["id"] for r in checked}!=schedule or len(checked)!=len(schedule):
    parser.error("The worksheet must contain every current sample ID exactly once.")
summary=Counter()
for item in checked:
    row=indexed[item["id"]]
    digest=hashlib.sha256((item["source_text"]+"\0"+item["target_text"]).encode()).hexdigest()
    if digest!=row["pair_sha256"] or str(row["line"])!=item["line"]:
        parser.error(f"The source text or locator changed: {row['id']}")
    verdict=item["verdict"].strip().lower()
    mark=item["human_checked"].strip().lower()
    corrected=item["corrected_category"].strip()
    note=item["notes"].strip()
    if mark=="no" and not verdict and not corrected:
        summary["pending"]+=1
        continue
    if mark=="no" and verdict in {"reject","unresolved"} and note:
        summary[verdict]+=1
        continue
    if mark!="yes" or verdict not in {"confirm","correct_category"} or not note:
        parser.error(f"Use yes only with a confirmation or corrected category and evidence notes: {row['id']}")
    if verdict=="correct_category":
        if corrected not in {"direct","substitute","general","omit"}:
            parser.error(f"Choose a valid corrected category: {row['id']}")
        row["category"]=corrected
        if corrected=="omit":
            row["anchor"]=""
    elif corrected:
        parser.error(f"Remove the corrected category for a confirmation: {row['id']}")
    row["human_checked"]="yes"
    summary[verdict]+=1
print(dict(summary))
if not args.write:
    raise SystemExit(0)
if summary["reject"] or summary["unresolved"]:
    parser.error("Resolve source exclusions first and replace their review slots.")
manifest["category"]=dict(Counter(r["category"] for r in rows))
manifest["student_verified"]=sum(r["human_checked"]=="yes" for r in rows)
for name,value in (("corpus.json",rows),("manifest.json",manifest),
                   ("corpus.js",{"rows":rows,"manifest":manifest})):
    body=json.dumps(value,ensure_ascii=False,indent=2)
    if name.endswith(".js"):
        body="window.DATASET = "+body+";"
    temporary=data/(name+".tmp")
    temporary.write_text(body+"\n",encoding="utf-8",newline="\n")
    temporary.replace(data/name)
