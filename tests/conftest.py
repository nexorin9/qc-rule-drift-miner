"""
pytest configuration for qc_rule_drift tests
"""

import sys
from pathlib import Path

# Add src/python to path for imports
src_python = Path(__file__).parent.parent / "src" / "python"
sys.path.insert(0, str(src_python))