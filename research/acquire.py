"""Download only the pinned byte ranges needed for the sampled frame."""
import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("private_directory", type=Path)
args = parser.parse_args()
manifest = json.loads((Path(__file__).resolve().parents[1]/"data/manifest.json").read_text(encoding="utf-8"))
args.private_directory.mkdir(parents=True,exist_ok=True)

def fetch(item):
    name,(start,end)=item
    path=args.private_directory/name
    digest=manifest["range_sha256"][name]
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest:
        return
    temp=path.with_suffix(".part")
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--retry","2","--max-time","150",
                    "--range",f"{start}-{end}","--header",f'If-Match: "{manifest["etag"]}"',
                    "--output",str(temp),manifest["source"]],check=True)
    blob=temp.read_bytes()
    if len(blob)!=end-start+1 or hashlib.sha256(blob).hexdigest()!=digest:
        raise ValueError(f"Unexpected bytes for {name}. The archive or range response changed.")
    temp.replace(path)

with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(fetch,manifest["ranges"].items()))
print("Verified both aligned archive ranges.")
