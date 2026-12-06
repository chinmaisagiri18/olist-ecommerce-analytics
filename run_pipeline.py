"""Run the whole pipeline end to end: ingest -> clean/load -> analyse -> export for Tableau."""
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).parent / "src"
STEPS = ["01_ingest.py", "02_clean_load.py", "03_analysis.py", "04_export_tableau.py"]

for step in STEPS:
    print(f"\n=== {step} ===")
    if subprocess.call([sys.executable, str(SRC / step)], cwd=SRC.parent) != 0:
        sys.exit(f"{step} failed")
print("\nPipeline complete.")
