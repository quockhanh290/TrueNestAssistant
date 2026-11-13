import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).parents[1]


def test_equal_length_streets_choose_first_textual_match_for_multiple_hash_seeds():
    script = (
        "import json; from geo import locations\n"
        "locations._DATA = {'street_by_norm': "
        "{'alpha road': 'Alpha Road', 'bravo lane': 'Bravo Lane'}}\n"
        "print(json.dumps([locations.find_street_in_text(text) for text in "
        "('Alpha Road then Bravo Lane', 'Bravo Lane then Alpha Road')]))\n"
    )
    results = []
    for seed in ("1", "3"):
        env = os.environ.copy()
        env["PYTHONHASHSEED"] = seed
        completed = subprocess.run(
            [sys.executable, "-c", script], cwd=ROOT, env=env,
            text=True, capture_output=True, check=True, timeout=30,
        )
        results.append(json.loads(completed.stdout))

    assert results == [
        ["Alpha Road", "Bravo Lane"],
        ["Alpha Road", "Bravo Lane"],
    ]
