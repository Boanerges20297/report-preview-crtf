"""Synchronize operational ARTE with the legacy consolidated feed."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.crtf.arte import ARTEConfig, ARTESynchronizer
from src.crtf.paths import DEFAULT_ARTE_REGISTRY, DEFAULT_CONSOLIDATED


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronize CRTF / ARTE")
    parser.add_argument("--csv", default=str(DEFAULT_CONSOLIDATED))
    parser.add_argument("--registry", default=str(DEFAULT_ARTE_REGISTRY))
    parser.add_argument("--iterations", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--status-only", action="store_true")
    args = parser.parse_args()

    sync = ARTESynchronizer(
        csv_path=args.csv,
        registry_path=args.registry,
        city="FORTALEZA",
        crime_type="CVLI",
        config=ARTEConfig(seed=args.seed, annealing_iterations=args.iterations),
    )
    payload = sync.inspect() if args.status_only else sync.sync(force=args.force).to_dict()
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
