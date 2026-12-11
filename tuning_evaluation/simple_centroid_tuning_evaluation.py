"""Tune the simple centroid baseline and evaluate the winner on separate development seeds."""

import argparse
import itertools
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
from tuning_evaluation.common import (
    INITIAL_SEEDS,
    REFINEMENT_SEEDS,
    DEVELOPMENT_CHECK_SEEDS,
    WAVE_CAP,
    MAX_STEPS,
    evaluate,
    metadata,
)

DISTANCES = (1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6)
TOLERANCES = (0.3, 0.5, 0.7)


def initial_grid():
    """Try each shooting distance with each movement tolerance."""
    return [dict(shoot_distance=d, centroid_tolerance=t) for d, t in itertools.product(DISTANCES, TOLERANCES)]


def refine(top):
    """Explore nearby valid values around the leading configurations."""
    choices = set()
    for config in top:
        for d, t in itertools.product((-0.1, 0, 0.1), repeat=2):
            distance = round(config['shoot_distance'] + d, 4)
            tolerance = round(config['centroid_tolerance'] + t, 4)
            if distance > 0 and tolerance >= 0:
                choices.add((distance, tolerance))
    return [dict(shoot_distance=d, centroid_tolerance=t) for d, t in sorted(choices)]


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
        / f'simple-centroid-tuning-evaluation-{datetime.now().strftime("%Y%m%d-%H%M%S-%f")}.json'
    )
    if output.exists():
        parser.error(f'Output already exists: {output}')
    initial = initial_grid()
    seeds = (INITIAL_SEEDS, REFINEMENT_SEEDS, DEVELOPMENT_CHECK_SEEDS)
    cap, limit, top_count = WAVE_CAP, MAX_STEPS, 5
    if args.smoke:
        initial = [
            {'shoot_distance': 1.2, 'centroid_tolerance': 0.3},
            {'shoot_distance': 2.0, 'centroid_tolerance': 0.5},
        ]
        seeds = (INITIAL_SEEDS[:1], REFINEMENT_SEEDS[:1], DEVELOPMENT_CHECK_SEEDS[:1])
        cap, limit, top_count = 1, 5000, 1
    start = time.monotonic()
    print(f'Output after all stages: {output}', flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        first = evaluate(pool, 'Initial', 'simple_centroid', initial, seeds[0], cap, limit, args.difficulty)
        top = [x['configuration'] for x in first[:top_count]]
        refined = evaluate(pool, 'Refinement', 'simple_centroid', refine(top), seeds[1], cap, limit, args.difficulty)
        winner = refined[0]['configuration']
        final = evaluate(pool, 'Development check', 'simple_centroid', [winner], seeds[2], cap, limit, args.difficulty)[
            0
        ]
    data = {
        'metadata': metadata(
            'simple_centroid',
            {'initial': seeds[0], 'refinement': seeds[1], 'development_check': seeds[2]},
            cap,
            limit,
            args.workers,
            time.monotonic() - start,
            args.smoke,
            'tuning_evaluation/simple_centroid_tuning_evaluation.py',
            args.difficulty,
        ),
        'ranking': 'highest cap rate; highest mean waves cleared; lowest mean lives lost; highest mean score; lowest mean ticks among capped games; ascending parameter values break exact ties',
        'initial': first,
        'selected_for_refinement': top,
        'refinement': refined,
        'best_configuration': winner,
        'development_check': final,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(f'Best: {winner}\nResults saved to {output}', flush=True)


if __name__ == '__main__':
    main()
