
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

scripts = [
    "src/api_client.py",
    "src/skill_analysis.py"
]

for script in scripts:
    print(f"\nRunning {script}...")

    subprocess.run(
        [sys.executable, str(PROJECT_DIR / script)],
        cwd=PROJECT_DIR,
        check=True
    )

print("\nPipeline completed successfully!")

