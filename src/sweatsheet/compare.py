"""compare.py -- compare each run's CSV distance with its GPS distance.

activities.csv gives every run a distance (RunRecord.distance_m). For runs
with a GPS file, parser.py also fills in gps_distance_m (haversine). This
module lines the two up so the team can decide which one to trust.

    comparisons = compare_distances(runs)       # one row per run with GPS
    stats = summarize_differences(comparisons)  # averages and counts

Difference is GPS minus CSV: positive means the GPS distance is longer.
Only runs that have both distances (and a CSV distance above 0) are compared.
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from .models import METERS_PER_MILE, RunRecord

# A run is flagged when the two distances differ by more than this many percent
FLAG_PERCENT = 2.0


@dataclass(frozen=True)
class DistanceComparison:
    run: RunRecord
    csv_miles: float
    gps_miles: float
    diff_miles: float  # gps - csv
    diff_percent: float  # relative to the CSV distance

    @property
    def flagged(self) -> bool:
        return abs(self.diff_percent) > FLAG_PERCENT


@dataclass(frozen=True)
class ComparisonStats:
    compared: int  # runs with both distances
    flagged: int  # runs differing by more than FLAG_PERCENT
    mean_percent: float  # average signed difference (bias)
    median_percent: float
    largest_percent: float  # biggest difference, by size (keeps its sign)
    total_csv_miles: float
    total_gps_miles: float


def compare_distances(runs: Iterable[RunRecord]) -> list[DistanceComparison]:
    """One comparison per run that has both a CSV and a GPS distance."""
    rows = []
    for run in runs:
        if run.gps_distance_m is None or run.distance_m <= 0:
            continue
        csv_miles = run.distance_m / METERS_PER_MILE
        gps_miles = run.gps_distance_m / METERS_PER_MILE
        diff = gps_miles - csv_miles
        rows.append(
            DistanceComparison(run, csv_miles, gps_miles, diff, diff / csv_miles * 100)
        )
    return rows


def summarize_differences(
    comparisons: Sequence[DistanceComparison],
) -> ComparisonStats | None:
    """Overall numbers for a list of comparisons, or None if it is empty."""
    if not comparisons:
        return None
    percents = [c.diff_percent for c in comparisons]
    return ComparisonStats(
        compared=len(comparisons),
        flagged=sum(1 for c in comparisons if c.flagged),
        mean_percent=statistics.fmean(percents),
        median_percent=statistics.median(percents),
        largest_percent=max(percents, key=abs),
        total_csv_miles=sum(c.csv_miles for c in comparisons),
        total_gps_miles=sum(c.gps_miles for c in comparisons),
    )
