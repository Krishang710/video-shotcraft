"""Write live_manifest.json (file hashes for live.py).

    python tools/make_manifest.py finished=s01_hospital,s02_contamination focus=s02_contamination
"""
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
opts = dict(a.split("=", 1) for a in sys.argv[1:])
names = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "live.py", "kk", "shots", "assets"],
                       cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
files = {}
for n in sorted(filter(None, names)):
    p = os.path.join(ROOT, n)
    if os.path.exists(p) and "audio/" not in n:
        files[n] = hashlib.sha256(open(p, "rb").read()).hexdigest()
old = {}
mp = os.path.join(ROOT, "live_manifest.json")
if os.path.exists(mp):
    old = json.load(open(mp))
fin = opts["finished"].split(",") if "finished" in opts else old.get("finished", [])
json.dump({"finished": fin, "focus": [x for x in opts.get("focus", "").split(",") if x], "files": files},
          open(mp, "w"), indent=1)
print(len(files), "files; finished:", fin)
