# DEALGAP acceptance (gate file, do not edit): the OPSACT turn 2 world (`w`) is reused as is.
import pathlib
import sys

_OPSACT = str(pathlib.Path(__file__).resolve().parent.parent / "opsact")
if _OPSACT not in sys.path:
    sys.path.insert(0, _OPSACT)

from opsact_r2_harness import admin_env, dbp, no_network, w, wire  # noqa: E402,F401
