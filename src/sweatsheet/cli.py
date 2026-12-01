"""Command line for sweatsheet: supports both summarizing a Strava export by week (default) or month."""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import replace
from datetime import timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import compare, metrics, plot
from .models import PeriodSummary, RunRecord

# Import the function, not the module: main() has a local variable named
# `parser` (the argparse one) that would hide a module with that name.
from .parser import load_export

#Settings
CSV_COLUMNS = ["period_start", "total_miles", "run_count",
               "longest_run_miles", "avg_pace", "warning"]
COMPARE_COLUMNS = ["date", "name", "csv_miles", "gps_miles",
                   "diff_miles", "diff_percent"]


# 1. Read what user typed
def build_parser() -> argparse.ArgumentParser:
    """List the command's options. argparse also makes --help."""
    parser = argparse.ArgumentParser(
        prog="sweatsheet", description="Summarize a Strava export."
    )
    parser.add_argument(
        "folder", type=Path, help="Strava export folder with activities.csv"
    )
    parser.add_argument(
        "--monthly", action="store_true", help="group by month instead of week"
    )
    parser.add_argument("--out", type=Path, help="save the summary as a CSV")
    parser.add_argument("--plot", type=Path, help="save a chart as a PNG")
    parser.add_argument("--last", type=int, default=12,
                        help="how many recent periods to show (default 12)")
    parser.add_argument("--year", type=int,
                        help="show one year instead of the recent periods")
    parser.add_argument("--threshold", type=float,
                        default=metrics.WEEKLY_JUMP_THRESHOLD,
                        help="warn when a week is more than this fraction "
                             "above its baseline (0.10 = 10%%, the default)")
    parser.add_argument("--min-previous-miles", type=float, default=10.0,
                        help="ignore baselines below this many miles "
                             "(default 10; 0 turns it off)")
    parser.add_argument("--baseline-weeks", type=int, default=1,
                        help="compare with the average of this many previous "
                             "weeks (default 1: just last week)")
    parser.add_argument("--timezone", metavar="ZONE",
                        help="time zone for days and weeks, e.g. "
                             "America/Los_Angeles (default: this computer's)")
    parser.add_argument("--gps", action="store_true",
                        help="also read the GPX/FIT files (slow: about a "
                             "minute for ~800 runs) to get GPS distances")
    parser.add_argument("--compare", action="store_true",
                        help="list each shown run's CSV distance next to its "
                             "GPS distance (turns on --gps)")
    parser.add_argument("--compare-out", type=Path,
                        help="save the CSV-vs-GPS comparison of ALL runs as "
                             "a CSV (turns on --gps)")
    return parser


# 2. Local time
# Strava writes times in UTC. Convert them so a late-evening run lands in
# the right day and week. Assumes all runs happen in one time zone.
def to_local_time(runs: list[RunRecord],
                  zone: ZoneInfo | None = None) -> list[RunRecord]:
    """Move each run's start to `zone`, or to this computer's time zone."""
    local = []
    for run in runs:
        start = run.start
        if start.tzinfo is None:  # Strava's naive time is UTC
            start = start.replace(tzinfo=timezone.utc)
        # astimezone(None) uses the computer's zone (daylight saving aware)
        local.append(replace(run, start=start.astimezone(zone)))
    return local


# 3. Results
def print_table(periods: list[PeriodSummary], warn_weeks: set) -> None:
    """Print one line per period. '!' marks a mileage jump."""
    print(f"{'Start':<11} {'Miles':>6} {'Runs':>5} {'Longest':>8} {'Pace':>6}")
    for p in periods:
        flag = "  !" if p.period_start in warn_weeks else ""
        print(
            f"{p.period_start}  {p.total_miles:6.1f} {p.run_count:5d} "
            f"{p.longest_run_miles:8.1f} {p.avg_pace:>6}{flag}"
        )


def write_csv(path: Path, periods: list[PeriodSummary], warn_weeks: set) -> None:
    """Save every period as one CSV row."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        for p in periods:
            writer.writerow(
                [
                    p.period_start,
                    f"{p.total_miles:.2f}",
                    p.run_count,
                    f"{p.longest_run_miles:.2f}",
                    p.avg_pace,
                    "yes" if p.period_start in warn_weeks else "",
                ]
            )


# 3b. CSV distance vs GPS distance
def print_comparison(comparisons: list[compare.DistanceComparison]) -> None:
    """Print one line per run and then the overall numbers."""
    if not comparisons:
        print("\nNo runs with GPS data to compare.")
        return
    print(
        f"\nCSV distance vs GPS distance "
        f"('*' = differs by more than {compare.FLAG_PERCENT:g}%)"
    )
    print(f"{'Date':<11} {'Name':<24} {'CSV mi':>7} {'GPS mi':>7} {'Diff %':>7}")
    for c in comparisons:
        flag = " *" if c.flagged else ""
        print(
            f"{c.run.run_date}  {c.run.name[:24]:<24} {c.csv_miles:7.2f} "
            f"{c.gps_miles:7.2f} {c.diff_percent:+7.1f}{flag}"
        )
    stats = compare.summarize_differences(comparisons)
    assert stats is not None
    print(
        f"\n{stats.compared} runs compared, {stats.flagged} differ by more "
        f"than {compare.FLAG_PERCENT:g}%."
    )
    print(
        f"Average difference {stats.mean_percent:+.2f}% "
        f"(median {stats.median_percent:+.2f}%, largest "
        f"{stats.largest_percent:+.1f}%)."
    )
    print(
        f"Total distance: {stats.total_csv_miles:.1f} mi by CSV, "
        f"{stats.total_gps_miles:.1f} mi by GPS."
    )


def write_comparison_csv(
    path: Path, comparisons: list[compare.DistanceComparison]
) -> None:
    """Save the comparison, one row per run."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COMPARE_COLUMNS)
        for c in comparisons:
            writer.writerow(
                [
                    c.run.run_date,
                    c.run.name,
                    f"{c.csv_miles:.3f}",
                    f"{c.gps_miles:.3f}",
                    f"{c.diff_miles:+.3f}",
                    f"{c.diff_percent:+.2f}",
                ]
            )


# 3b. CSV distance vs GPS distance
def print_comparison(comparisons: list[compare.DistanceComparison]) -> None:
    """Print one line per run and then the overall numbers."""
    if not comparisons:
        print("\nNo runs with GPS data to compare.")
        return
    print(f"\nCSV distance vs GPS distance "
          f"('*' = differs by more than {compare.FLAG_PERCENT:g}%)")
    print(f"{'Date':<11} {'Name':<24} {'CSV mi':>7} {'GPS mi':>7} {'Diff %':>7}")
    for c in comparisons:
        flag = " *" if c.flagged else ""
        print(f"{c.run.run_date}  {c.run.name[:24]:<24} {c.csv_miles:7.2f} "
              f"{c.gps_miles:7.2f} {c.diff_percent:+7.1f}{flag}")
    stats = compare.summarize_differences(comparisons)
    assert stats is not None
    print(f"\n{stats.compared} runs compared, {stats.flagged} differ by more "
          f"than {compare.FLAG_PERCENT:g}%.")
    print(f"Average difference {stats.mean_percent:+.2f}% "
          f"(median {stats.median_percent:+.2f}%, largest "
          f"{stats.largest_percent:+.1f}%).")
    print(f"Total distance: {stats.total_csv_miles:.1f} mi by CSV, "
          f"{stats.total_gps_miles:.1f} mi by GPS.")


def write_comparison_csv(path: Path,
                         comparisons: list[compare.DistanceComparison]) -> None:
    """Save the comparison, one row per run."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COMPARE_COLUMNS)
        for c in comparisons:
            writer.writerow([c.run.run_date, c.run.name, f"{c.csv_miles:.3f}",
                             f"{c.gps_miles:.3f}", f"{c.diff_miles:+.3f}",
                             f"{c.diff_percent:+.2f}"])


# 4. Everything together
def main(argv: list[str] | None = None) -> int:
    """Run sweatsheet. Returns 0 if it worked, 1 if the input was bad."""
    parser = build_parser()
    args = parser.parse_args(argv)
    # Check the options
    if args.last < 1:
        parser.error("--last must be at least 1")   # exits with code 2
    if args.threshold < 0:
        parser.error("--threshold cannot be negative")
    if args.min_previous_miles < 0:
        parser.error("--min-previous-miles cannot be negative")
    if args.baseline_weeks < 1:
        parser.error("--baseline-weeks must be at least 1")
    zone = None   # None = this computer's time zone
    if args.timezone:
        try:
            zone = ZoneInfo(args.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            parser.error(f"unknown time zone: {args.timezone}")
    period = "month" if args.monthly else "week"

    # Any bad input below is printed as one 'error:' line
    try:
        if not args.folder.is_dir():
            raise ValueError(f"folder not found: {args.folder}")
        # Load the runs (parser.py). A bad file raises an error that is caught
        # below; a bad row is skipped and reported, and the other rows are used.
        # load_export also raises if the file has no runs at all.
        want_compare = args.compare or args.compare_out is not None
        # Reading GPS files is slow, so it only happens when asked for
        result = load_export(args.folder, read_gps=args.gps or want_compare)
        for problem in result.problems:
            print(f"warning: skipped {problem}", file=sys.stderr)
        # GPS-file problems: the run is still used, with its CSV distance
        for note in result.notes:
            print(f"warning: {note}", file=sys.stderr)
        runs = to_local_time(result.runs, zone)

        # Math (from metrics.py)
        periods = metrics.summarize(runs, period)
        warnings = [] if args.monthly else metrics.weekly_jump_warnings(
            periods, threshold=args.threshold,
            min_previous_miles=args.min_previous_miles,
            baseline_weeks=args.baseline_weeks)
        warn_weeks = {w.week_start for w in warnings}
        # Pick which periods to show: one year or most recent ones
        if args.year:
            shown = [p for p in periods if p.period_start.year == args.year]
            if not shown:
                raise ValueError(f"no runs in {args.year}")
        else:
            shown = periods[-args.last :]

        # Print table, pace trend, and warnings for shown periods
        print(f"Read {len(runs)} runs.\n")
        print_table(shown, warn_weeks)
        print(
            f"\nPace trend: {metrics.describe_trend(metrics.pace_trend_slope(shown))}"
        )
        for w in warnings:
            if shown[0].period_start <= w.week_start <= shown[-1].period_start:
                print(f"\n{w.message}")

        # CSV vs GPS distance (runs that fall in the shown periods)
        if want_compare:
            in_period = (metrics.week_start if period == "week"
                         else metrics.month_start)
            shown_starts = {p.period_start for p in shown}
            if args.compare:
                print_comparison(compare.compare_distances(
                    r for r in runs if in_period(r.run_date) in shown_starts))
            if args.compare_out:
                write_comparison_csv(args.compare_out,
                                     compare.compare_distances(runs))
                print(f"\nSaved {args.compare_out}")

        # Save files only if user asked
        if args.out:
            write_csv(args.out, periods, warn_weeks)
            print(f"\nSaved {args.out}")
        if args.plot:
            label = str(args.year) if args.year else "Recent"
            plot.plot_mileage(shown, args.plot, period, warn_weeks, label,
                              args.threshold, args.baseline_weeks)
            print(f"Saved {args.plot}")
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


# Runs main() when this file is started from terminal
if __name__ == "__main__":
    sys.exit(main())
