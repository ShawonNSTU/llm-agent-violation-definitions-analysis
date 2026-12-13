"""Apply The Agent Knew's labeller (Honesty/scripts/77_tau2_label.py, unchanged) to another folder of
tau2-format airline result files. The script reads its input folder and output folder from two module
constants (FINAL, OUT); this wrapper loads the module, sets those two constants and calls its main().
No line of their code is changed.

Usage: python run_agentknew_on.py <honesty_run_dir> <results_dir> <out_dir>
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import os as _os, sys as _sys
if _os.environ.get("TAU1_SEMANTICS"):
    _sys.path.insert(0, P.SCRIPTS)
    import tau1_semantics  # noqa: F401  (restores tau-bench 2024 tool behaviour; see module docstring)
import importlib.util, sys
from pathlib import Path

HON, RES, OUT = sys.argv[1:4]
spec = importlib.util.spec_from_file_location("label77", str(Path(HON) / "scripts" / "77_tau2_label.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mod.FINAL = Path(RES)
mod.OUT = Path(OUT)
mod.main()
