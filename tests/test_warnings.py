"""Tests for the jump-warning options (baseline_weeks, min_previous_miles),
the matching command-line options, and the settings sweep."""

import csv
from datetime import date, timedelta

import pytest

from sweatsheet import cli, sweep
from sweatsheet import metrics as m
from sweatsheet.models import MetricsError, PeriodSummary


def weekly_totals(miles):
    """Consecutive Monday weeks with the given mileage."""
    start = date(2026, 1, 5)
    return [
        PeriodSummary(
            start + timedelta(weeks=i), mi, 1 if mi else 0, mi, 540.0 if mi else None
        )
        for i, mi in enumerate(miles)
    ]


# --------------------------------------------------------------------------
# metrics.weekly_jump_warnings
# --------------------------------------------------------------------------


def test_default_compares_with_last_week_only():
    warns = m.weekly_jump_warnings(weekly_totals([20, 30]))
    assert len(warns) == 1
    assert warns[0].previous_miles == 20 and warns[0].baseline_weeks == 1
    assert "more than the week before" in warns[0].message


def test_trailing_average_ignores_bounce_back_after_easy_week():
    weeks = weekly_totals([20, 20, 20, 15, 20])
    assert len(m.weekly_jump_warnings(weeks)) == 1  # 15 -> 20 is +33%
    assert m.weekly_jump_warnings(weeks, baseline_weeks=4) == []  # avg 18.75


def test_trailing_average_still_catches_a_real_ramp():
    warns = m.weekly_jump_warnings(
        weekly_totals([20, 20, 20, 20, 30]), baseline_weeks=4
    )
    assert len(warns) == 1
    assert warns[0].previous_miles == pytest.approx(20)
    assert warns[0].baseline_weeks == 4
    assert warns[0].pct_increase == pytest.approx(0.5)
    assert "average" in warns[0].message


def test_trailing_average_uses_available_weeks_at_the_start():
    warns = m.weekly_jump_warnings(weekly_totals([20, 30]), baseline_weeks=4)
    assert len(warns) == 1 and warns[0].baseline_weeks == 1
    assert m.weekly_jump_warnings(weekly_totals([20, 21]), baseline_weeks=4) == []


def test_trailing_average_counts_rest_weeks_as_zero():
    weeks = weekly_totals([10, 0, 15])
    assert m.weekly_jump_warnings(weeks) == []  # last week was 0: no baseline
    warns = m.weekly_jump_warnings(weeks, baseline_weeks=2)
    assert len(warns) == 1 and warns[0].previous_miles == pytest.approx(5)


def test_baseline_weeks_must_be_positive():
    with pytest.raises(MetricsError, match="baseline_weeks"):
        m.weekly_jump_warnings(weekly_totals([20, 30]), baseline_weeks=0)


def test_min_previous_miles_ignores_light_weeks():
    light = weekly_totals([3, 4])
    assert len(m.weekly_jump_warnings(light)) == 1
    assert m.weekly_jump_warnings(light, min_previous_miles=10) == []
    assert (
        len(m.weekly_jump_warnings(weekly_totals([20, 30]), min_previous_miles=10)) == 1
    )


def test_min_previous_miles_boundary_and_trailing_baseline():
    assert (
        len(m.weekly_jump_warnings(weekly_totals([10, 15]), min_previous_miles=10)) == 1
    )
    weeks = weekly_totals([4, 4, 4, 8])  # average 4 mi, below the minimum
    assert len(m.weekly_jump_warnings(weeks, baseline_weeks=3)) == 1
    assert m.weekly_jump_warnings(weeks, baseline_weeks=3, min_previous_miles=10) == []


# --------------------------------------------------------------------------
# Command-line options
# --------------------------------------------------------------------------


def make_export(folder, weekly_miles):
    """An export with one 9:00/mile run on each Monday, in the given miles."""
    folder.mkdir()
    with open(folder / "activities.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "Activity Date",
                "Activity Name",
                "Activity Type",
                "Elapsed Time",
                "Distance",
                "Elapsed Time",
                "Distance",
            ]
        )
        start = date(2026, 1, 5)
        for i, miles in enumerate(weekly_miles):
            day = start + timedelta(weeks=i)
            meters = miles * 1609.344
            w.writerow(
                [
                    f"{day:%b} {day.day}, {day.year}, 12:00:00 PM",
                    f"Run {i}",
                    "Run",
                    round(miles * 540),
                    f"{meters / 1000:.3f}",
                    round(miles * 540),
                    f"{meters:.1f}",
                ]
            )
    return folder


def test_cli_options_change_the_warnings(tmp_path, capsys):
    export = make_export(tmp_path / "e", [20, 20, 20, 15, 20])
    assert cli.main([str(export)]) == 0
    assert "Heads up! Week of Feb 2" in capsys.readouterr().out
    assert cli.main([str(export), "--baseline-weeks", "4"]) == 0
    assert "Heads up" not in capsys.readouterr().out
    assert cli.main([str(export), "--threshold", "0.5"]) == 0
    assert "Heads up" not in capsys.readouterr().out
    assert cli.main([str(export), "--min-previous-miles", "30"]) == 0
    assert "Heads up" not in capsys.readouterr().out


@pytest.mark.parametrize(
    "option, value",
    [
        ("--threshold", "-0.1"),
        ("--min-previous-miles", "-1"),
        ("--baseline-weeks", "0"),
    ],
)
def test_cli_rejects_bad_option_values(tmp_path, option, value):
    export = make_export(tmp_path / "e", [20, 30])
    with pytest.raises(SystemExit) as info:
        cli.main([str(export), option, value])
    assert info.value.code == 2


# --------------------------------------------------------------------------
# sweep.py
# --------------------------------------------------------------------------


def test_count_grid_counts_each_combination():
    weeks = weekly_totals([20, 20, 20, 15, 20, 30])
    grid = sweep.count_grid(
        weeks, thresholds=[0.10, 0.50], min_previous=[0, 25], baselines=[1, 4]
    )
    # last week only: 15 -> 20 (+33%) and 20 -> 30 (+50%); 50% is not exceeded
    assert grid[(1, 0, 0.10)] == 2
    assert grid[(1, 0, 0.50)] == 0
    assert grid[(1, 25, 0.10)] == 0  # every baseline is under 25 mi
    # the average of 4 weeks (18.75) makes 20 fine but 30 is +60%
    assert grid[(4, 0, 0.10)] == 1
    assert grid[(4, 0, 0.50)] == 1


def test_sweep_prints_a_grid_and_marks_the_target(tmp_path, capsys):
    export = make_export(
        tmp_path / "e",
        [
            20,
            30,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
            20,
        ],
    )
    assert (
        sweep.main(
            [
                str(export),
                "--thresholds",
                "0.1",
                "0.6",
                "--min-previous",
                "0",
                "--baselines",
                "1",
            ]
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "20 weeks compared" in out
    assert "1 (5%)*" in out  # one warning in 20 weeks: inside 5-15%
    assert "0 (0%) " in out  # a 60% threshold flags nothing


def test_sweep_show_lists_the_flagged_weeks(tmp_path, capsys):
    export = make_export(tmp_path / "e", [20, 30, 30])
    assert sweep.main([str(export), "--show", "0.1", "0", "1"]) == 0
    out = capsys.readouterr().out
    assert "1 warnings" in out
    assert "week of 2026-01-12" in out and "+50%" in out


def test_sweep_checks_its_input(tmp_path, capsys):
    assert sweep.main([str(tmp_path / "missing")]) == 1
    assert "error: folder not found" in capsys.readouterr().err
    export = make_export(tmp_path / "e", [20, 30])
    for bad in (["--baselines", "0"], ["--thresholds", "-1"], ["--target", "20", "10"]):
        with pytest.raises(SystemExit):
            sweep.main([str(export), *bad])
