"""Evaluate the professor's unchanged random baseline on development-check seeds."""

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tuning_evaluation.common import DEVELOPMENT_CHECK_SEEDS, WAVE_CAP, MAX_STEPS, evaluate, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=max(1, min(4, os.cpu_count() or 1)))
    parser.add_argument('--output', type=Path, help='New JSON results file')
    parser.add_argument('--smoke', action='store_true', help='Small workflow check, not an evaluation')
    parser.add_argument('--difficulty', choices=('standard', 'hard'), default='standard')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    output = (
        args.output
        or ROOT
        / 'tuning_evaluation'
        / 'results'
        / f'random-evaluation-{datetime.now().strftime("%Y%m%d-%H%M%S-%f")}.json'
    )
    if output.exists():
        parser.error(f'Output already exists: {output}')
    seeds = DEVELOPMENT_CHECK_SEEDS[:2] if args.smoke else DEVELOPMENT_CHECK_SEEDS
    cap, limit = (1, 5000) if args.smoke else (WAVE_CAP, MAX_STEPS)
    start = time.monotonic()
    print(f'Output after evaluation: {output}', flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = evaluate(pool, 'Development check', 'random', [{}], seeds, cap, limit, args.difficulty)[0]
    data = {
        'metadata': metadata(
            'random',
            {'development_check': seeds},
            cap,
            limit,
            args.workers,
            time.monotonic() - start,
            args.smoke,
            'tuning_evaluation/random_evaluation.py',
            args.difficulty,
        ),
        'development_check': results,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(f'Results saved to {output}', flush=True)


if __name__ == '__main__':
    main()
