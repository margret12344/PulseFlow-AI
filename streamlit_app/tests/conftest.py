import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Make `pulseflow_ui` (in the parent folder) and the helpers here importable.
for path in (HERE.parent, HERE):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))