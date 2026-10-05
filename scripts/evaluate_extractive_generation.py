"""Run the deterministic synthetic comparison without model loading or network calls."""
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.extractive_generation import compare_scripted_generation


if __name__ == "__main__":
    print(json.dumps(compare_scripted_generation(), indent=2))
