"""Validate provenance, sampling, exclusions and the public/private boundary."""
import argparse
import csv
import hashlib
import json
import random
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from pipeline import ROOT, prefix

parser=argparse.ArgumentParser()
parser.add_argument("private_directory",type=Path)
parser.add_argument("--student-review", type=Path, help="Replay a private review CSV after rebuilding the baseline.")
args=parser.parse_args()
path=args.private_directory.resolve()
def read(filename):
    return json.loads((ROOT/filename).read_text(encoding="utf-8"))
rows=read("data/corpus.json")
manifest=read("data/manifest.json")
assert len(rows)==550 and len({r["line"] for r in rows})==550
assert all(not ({"source_text","target_text"} & r.keys()) for r in rows)
assert all(r["human_checked"] in {"yes","no"} and r["direction"]=="unknown" for r in rows)
verified = {r["id"] for r in rows if r["human_checked"]=="yes"}
assert len(verified) == manifest.get("student_verified", 0)
assert verified <= set(manifest["review_ids"])
assert Counter(r["category"] for r in rows)==manifest["category"]
assert Counter(r["source_structure"] for r in rows)==manifest["address_type"]
for name,digest in manifest["range_sha256"].items():
    assert hashlib.sha256((path/name).read_bytes()).hexdigest()==digest
en=prefix(path/"en.bin","OpenSubtitles.en-zh_CN.en")
zh=prefix(path/"zh.bin","OpenSubtitles.en-zh_CN.zh_CN")
for row in rows:
    line=row["line"]-1
    assert hashlib.sha256((en[line]+"\0"+zh[line]).encode()).hexdigest()==row["pair_sha256"]
def sheet(name):
    with (ROOT/"research"/name).open(encoding="utf-8-sig",newline="") as file:
        return list(csv.DictReader(file))
rejected=sheet("rejected.csv")
assert len(rejected)+manifest["eligible"]==manifest["counts"]["edge_candidates"]
assert not ({r["line"] for r in rejected} & {str(r["line"]) for r in rows})
pilot=sheet("pilot100.csv")
trial=sheet("codebook-pilot25.csv")
assert len(pilot)==100 and len(trial)==25
assert {r["line"] for r in trial}<={r["line"] for r in pilot}
assert not ({r["line"] for r in pilot}&{str(r["line"]) for r in rows})
review=sheet("human_review_sample.csv")
assert [r["id"] for r in review]==manifest["review_ids"]
assert len({r["id"] for r in review})==50 and {r["id"] for r in review}<={r["id"] for r in rows}
assert all(not r["source_text"] and not r["target_text"] for r in review)
with tempfile.TemporaryDirectory() as tmp:
    target=Path(tmp)
    (target/"research").mkdir()
    private=target/"scratch"
    private.mkdir()
    for part in manifest["ranges"]:
        shutil.copyfile(path/part,private/part)
    shutil.copyfile(ROOT/"research/pipeline.py",target/"research/pipeline.py")
    subprocess.run([sys.executable,str(target/"research/pipeline.py"),str(private)],check=True,stdout=subprocess.DEVNULL)
    if args.student_review:
        shutil.copyfile(ROOT/"research/apply_student_review.py",target/"research/apply_student_review.py")
        subprocess.run([sys.executable,str(target/"research/apply_student_review.py"),str(args.student_review.resolve()),"--write"],check=True)
    elif verified:
        parser.error("Supply --student-review to replay the private review overlay for byte-for-byte verification.")
    for filename in ("data/corpus.json","data/corpus.js","data/manifest.json","research/rejected.csv","research/pilot100.csv","research/codebook-pilot25.csv","research/human_review_sample.csv"):
        assert (ROOT/filename).read_bytes()==(target/filename).read_bytes(), filename
print("PASS: archive hashes, 550 original pair hashes, sample and excluded IDs, 100/25/50 ledgers, public text exclusion and byte-for-byte rebuild.")
