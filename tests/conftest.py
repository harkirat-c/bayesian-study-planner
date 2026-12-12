"""Puts src/ and scenarios/ on the path so tests import them the same way the
rest of the project does.
"""

import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "src"))
sys.path.insert(0, str(root / "scenarios"))
