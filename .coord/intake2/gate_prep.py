"""Gate material for INTAKE2. Writes diff, simulator delta and red classification under .coord/intake2/gate/."""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = r"D:\TrueNest\TrueNestAssistant"
TREE = r"D:\TrueNest\TrueNestNAME"
OUT = os.path.join(ROOT, ".coord", "intake2", "gate")
os.makedirs(OUT, exist_ok=True)
FILES = ["bot.py", "db/listing_rules.py", "db/paste_drafts.py", "docs/flows/flows-2026-10-18.md",
         "feat_clients.py", "feat_intake.py", "parser.py", "webapp/api_clients_deals.py"]

diff = subprocess.run(["git", "-C", TREE, "diff", "--ignore-space-at-eol", "30cbdaa", "--"] + FILES,
                      capture_output=True, text=True, encoding="utf-8").stdout
open(os.path.join(OUT, "diff.patch"), "w", encoding="utf-8").write(diff)
print("diff lines", diff.count("\n"))

read = lambda p: open(p, encoding="utf-8").read().splitlines()
old = read(os.path.join(ROOT, ".coord", "brokersim", "out_fwd5f", "brokersim.md"))
new = read(os.path.join(ROOT, ".coord", "brokersim", "out_intake2", "brokersim.md"))
so, sn = set(old), set(new)
with open(os.path.join(OUT, "brokersim_delta.md"), "w", encoding="utf-8") as f:
    section = ""
    for line in new:
        if line.startswith("## "):
            section = line
        if line not in so:
            f.write(f"NEW [{section[:30]}] {line[:230]}\n")
    for line in old:
        if line not in sn:
            f.write(f"OLD {line[:230]}\n")
print("simulator lines only old", len(so - sn), "only new", len(sn - so))

env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "--tb=line",
                    "tests/test_anthropic_workspace.py", "tests/acceptance/groupd/test_gd_r9_share_page.py"],
                   cwd=TREE, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
print("alone:", r.stdout.strip().splitlines()[-1][:120])
