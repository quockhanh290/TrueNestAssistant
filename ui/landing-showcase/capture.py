"""Generate original UI captures for the landing page using existing repo test harnesses.
Run only in a local development checkout, not production.
"""
import os
import sys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = [
    ("ui/bwfix3-2026-11-28/test_shoot.py", "not dark"),
    ("ui/linkqr-2026-11-28/test_shoot.py", "not dark"),
    ("ui/mock-v3-broker-rest-2026-11-25/test_shoot.py", "test_data and light"),
    ("ui/defaults1-2026-11-29/test_shoot.py", "test_shoot_defaults and light"),
    ("ui/clientread-2026-11-28/test_shoot.py", "test_shoot_detail and light"),
    ("ui/mock-v3-leftovers-2026-11-26/test_shoot.py", "test_shoot and not dark"),
    ("ui/v3-help-2026-11-28/test_shoot.py", "test_shoot_help and light"),
    ("ui/v3-renter-code-2026-11-28/test_shoot_r3.py", "test_shoot_r3"),
    ("tests/acceptance/v3_schedule_2026_11_25/shoot_s3.py", "test_shoot_ready_flow and light"),
]
def main():
    failures = []
    for path, expr in TASKS:
        print("\n=== " + path, flush=True)
        env = dict(os.environ)
        env["SHOT_TAG"] = "sau"
        env["V3REST_OUT"] = "png"
        env["S3_SHOTS"] = str(ROOT / ".coord/v3-schedule-2026-11-25/shots")
        result = subprocess.run([sys.executable, "-m", "pytest", path, "-q", "-p", "no:cacheprovider", "-k", expr], cwd=ROOT, env=env)
        if result.returncode:
            failures.append(path)
    print("Capture failures:", failures or "none")
    return bool(failures)
if __name__ == "__main__":
    sys.exit(main())
