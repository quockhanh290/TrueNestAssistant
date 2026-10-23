import os
import subprocess
from pathlib import Path


def test_v2_prefill_runs_real_platform_and_router():
    env = os.environ.copy()
    env["BOT_DB_PATH"] = str(Path(os.environ.get("TEMP", ".")) / "btn6-prefill-test.db")
    result = subprocess.run(
        ["node", str(Path(__file__).with_suffix(".js"))],
        cwd=Path(__file__).parents[1], env=env, text=True,
        capture_output=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
