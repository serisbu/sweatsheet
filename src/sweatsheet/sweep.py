"""sweep.py -- see how many jump warnings each setting would give.

The mileage-jump warning has three settings (metrics.weekly_jump_warnings):

    threshold           how far above the baseline counts as a jump
    min_previous_miles  ignore baselines lighter than this
    baseline_weeks      compare with last week (1) or the average of N weeks

This script tries many combinations on one or more Strava exports and prints
how many weeks each one would flag, so the team can pick settings from
numbers instead of guesses.

    uv run python -m sweatsheet.sweep EXPORT_FOLDER [MORE_FOLDERS ...]
    uv run python -m sweatsheet.sweep activities --show 0.2 10 3

Reading the grid: each cell is "warnings (share of weeks)". A '*' marks cells
inside the target range (--target LOW HIGH, in percent of weeks; default
5 to 15). --show THRESHOLD MIN_MILES BASELINE_WEEKS lists the actual weeks that
one combination flags, so you can judge whether they are real jumps.

The reading of GPS files is skipped here (it is slow and not needed).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import metrics
from .cli import to_local_time
from .models import PeriodSummary
from .parser import load_export

DEFAULT_THRESHOLDS = (0.10, 0.15, 0.20, 0.25, 0.30)
DEFAULT_MIN_PREVIOUS = (0.0, 5.0, 10.0, 15.0)
DEFAULT_BASELINES = (1, 2, 3, 4)

Setting = tuple[int, float, float]  # (baseline_weeks, min_previous_miles, threshold)


def count_grid(
    weekly: Sequence[PeriodSummary],
    thresholds: Sequence[float] = DEFAULT_THRESHOLDS,
    min_previous: Sequence[float] = DEFAULT_MIN_PREVIOUS,
    baselines: Sequence[int] = DEFAULT_BASELINES,
) -> dict[Setting, int]:
    """Number of warnings for every combination of the three settings."""
    grid: dict[Setting, int] = {}
    for baseline in baselines:
        for minimum in min_previous:
            for threshold in thresholds:
                grid[(baseline, minimum, threshold)] = len(
                    metrics.weekly_jump_warnings(
                        weekly,
                        threshold=threshold,
                        min_previous_miles=minimum,
                        baseline_weeks=baseline,
                    )
                )
    return grid


def format_grid(
    label: str,
    weekly: Sequence[PeriodSummary],
    grid: dict[Setting, int],
    target: tuple[float, float],
) -> str:
    """The grid as text, one block per baseline."""
    compared = max(len(weekly) - 1, 0)  # the first week has nothing before it
    low, high = target
    thresholds = sorted({t for _, _, t in grid})
    baselines = sorted({b for b, _, _ in grid})
    minimums = sorted({m for _, m, _ in grid})
    lines = [
        f"{label}: {compared} weeks compared ('*' = {low:g}-{high:g}% of weeks flagged)"
    ]
    for baseline in baselines:
        what = (
            "last week"
            if baseline == 1
            else f"average of the previous {baseline} weeks"
        )
        lines.append("")
        lines.append(f"  baseline: {what}")
        header = "".join(f"{t:>14.0%}" for t in thresholds)
        lines.append(f"  {'min baseline mi':<16}{header}   <- threshold")
        for minimum in minimums:
            cells = []
            for threshold in thresholds:
                n = grid[(baseline, minimum, threshold)]
                share = n / compared * 100 if compared else 0.0
                star = "*" if low <= share <= high else " "
                cells.append(f"{f'{n} ({share:.0f}%)':>13}{star}")
            lines.append(f"  {minimum:<16g}{''.join(cells)}")
    return "\n".join(lines)


def format_flagged(
    label: str,
    weekly: Sequence[PeriodSummary],
    threshold: float,
    minimum: float,
    baseline: int,
) -> str:
    """The weeks one combination flags, with the numbers behind each."""
    warnings = metrics.weekly_jump_warnings(
        weekly, threshold=threshold, min_previous_miles=minimum, baseline_weeks=baseline
    )
    lines = [
        f"{label}: threshold {threshold:.0%}, baseline at least "
        f"{minimum:g} mi, baseline {baseline} week(s) -> "
        f"{len(warnings)} warnings"
    ]
    for w in warnings:
        lines.append(
            f"  week of {w.week_start}  {w.current_miles:5.1f} mi vs "
            f"{w.previous_miles:5.1f} mi baseline  "
            f"({w.pct_increase:+.0%})"
        )
    return "\n".join(lines)


def weekly_summaries(folder: Path) -> list[PeriodSummary]:
    """Load one export and return its weekly totals (local time, gaps filled)."""
    result = load_export(folder, read_gps=False)
    return metrics.summarize(to_local_time(result.runs), "week")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m sweatsheet.sweep",
        description="Count jump warnings for many threshold/baseline settings.",
    )
    parser.add_argument(
        "folders", type=Path, nargs="+", help="one or more Strava export folders"
    )
    parser.add_argument(
        "--thresholds",
        type=float,
        nargs="+",
        default=list(DEFAULT_THRESHOLDS),
        metavar="T",
        help="thresholds to try as fractions (0.15 = 15%%)",
    )
    parser.add_argument(
        "--min-previous",
        type=float,
        nargs="+",
        default=list(DEFAULT_MIN_PREVIOUS),
        metavar="MI",
        help="minimum baseline miles to try",
    )
    parser.add_argument(
        "--baselines",
        type=int,
        nargs="+",
        default=list(DEFAULT_BASELINES),
        metavar="N",
        help="baseline lengths to try, in weeks",
    )
    parser.add_argument(
        "--target",
        type=float,
        nargs=2,
        default=(5.0, 15.0),
        metavar=("LOW", "HIGH"),
        help="aim for this percent of weeks flagged (default 5 15)",
    )
    parser.add_argument(
        "--show",
        type=float,
        nargs=3,
        metavar=("THRESHOLD", "MIN_MILES", "BASELINE_WEEKS"),
        help="also list the weeks flagged by one combination",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if min(args.baselines) < 1:
        parser.error("--baselines must be at least 1")
    if min(args.thresholds) < 0 or min(args.min_previous) < 0:
        parser.error("--thresholds and --min-previous cannot be negative")
    if args.target[0] > args.target[1]:
        parser.error("--target LOW must not be above HIGH")

    try:
        for index, folder in enumerate(args.folders):
            if not folder.is_dir():
                raise ValueError(f"folder not found: {folder}")
            weekly = weekly_summaries(folder)
            grid = count_grid(
                weekly, args.thresholds, args.min_previous, args.baselines
            )
            if index:
                print()
            print(
                format_grid(
                    folder.name or str(folder),
                    weekly,
                    grid,
                    (args.target[0], args.target[1]),
                )
            )
            if args.show:
                threshold, minimum, baseline = args.show
                print()
                print(
                    format_flagged(
                        folder.name or str(folder),
                        weekly,
                        threshold,
                        minimum,
                        int(baseline),
                    )
                )
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
