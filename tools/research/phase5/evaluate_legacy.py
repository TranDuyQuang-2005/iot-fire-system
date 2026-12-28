"""Load the unchanged Phase 4 evidence helpers without importing their CLI."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

path = Path(__file__).resolve().parents[1] / "phase4/evaluate.py"
spec = spec_from_file_location("phase4_evidence", path)
legacy = module_from_spec(spec)
sys.path.insert(0,str(path.parent))
try:
    spec.loader.exec_module(legacy)
finally:
    sys.path.pop(0)
