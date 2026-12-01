"""Tests for parser.py: reading activities.csv (SPEC section 2).

GPS file reading through the parser is tested in test_gps.py, so every test
here uses read_gps=False.
"""

import csv
from datetime import datetime
import pytest
from sweatsheet import parser
from sweatsheet.models import MetricsError

# -------------------------------------------------------
# Functions for tests to emulate Strava's activities.csv
# -------------------------------------------------------

# Sample activities.csv header
HEADER = [
    "Activity Date",
    "Activity Name",
    "Activity Type",
    "Elapsed Time",
    "Distance",
    "Elapsed Time",
    "Distance",
]
DATE = "Nov 3, 2026, 12:01:22 PM"


def row(
    date=DATE,
    name="Morning Run",
    kind="Run",
    elapsed="3240",
    km="6.68",
    elapsed2="9999",
    meters="6683.6",
):
    """Sample activities.csv row"""
    return [date, name, kind, elapsed, km, elapsed2, meters]


def write_csv(folder, rows, header=HEADER):
    """Write folder/activities.csv and return its path."""
    folder.mkdir(exist_ok=True)
    path = folder / "activities.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if header is not None:
            writer.writerow(header)
        writer.writerows(rows)
    return path


def read(tmp_path, rows, header=HEADER):
    """Read the rows with read_activities_csv (no GPS)."""
    path = write_csv(tmp_path / "export", rows, header)
    return parser.read_activities_csv(path, read_gps=False)


def load(folder):
    return parser.load_export(folder, read_gps=False)


# --------------------------------------------------------------------------
# Tests 1 - 3: Which activities count as runs
# --------------------------------------------------------------------------


def test_only_run_type_is_kept(tmp_path):
    result = read(
        tmp_path,
        [row(kind="Ride"), row(kind="Run"), row(kind="Yoga"), row(kind="Walk")],
    )
    assert len(result.runs) == 1
    assert result.problems == []


def test_trail_and_virtual_runs_are_skipped(tmp_path):
    result = read(tmp_path, [row(kind="Trail Run"), row(kind="Virtual Run")])
    assert result.runs == []
    assert result.problems == []


def test_run_type_ignores_spaces_but_not_case(tmp_path):
    result = read(
        tmp_path,
        [
            row(name="spaced", kind="  Run "),
            row(name="lower", kind="run"),
            row(name="upper", kind="RUN"),
        ],
    )
    assert [r.name for r in result.runs] == ["spaced"]


# --------------------------------------------------------------------------
# Tests 4 - 11: Columns with correct parsing
# --------------------------------------------------------------------------


def test_reads_example_row(tmp_path):
    [run] = read(tmp_path, [row()]).runs
    # Start is kept as written (UTC); the CLI converts it to local time.
    assert run.start == datetime(2026, 11, 3, 12, 1, 22)
    assert run.start.tzinfo is None
    assert run.distance_m == 6683.6
    assert run.duration_s == 3240.0
    assert run.source == "csv"
    assert run.name == "Morning Run"


def test_distance_uses_second_column(tmp_path):
    [run] = read(tmp_path, [row(km="1.0", meters="5000")]).runs
    assert run.distance_m == 5000


def test_distance_falls_back_to_km(tmp_path):
    [run] = read(tmp_path, [row(km="6.5", meters="")]).runs
    assert run.distance_m == pytest.approx(6500)


def test_distance_falls_back_to_km_when_meters_not_a_number(tmp_path):
    result = read(tmp_path, [row(km="6.5", meters="abc")])
    [run] = result.runs
    assert run.distance_m == pytest.approx(6500)
    assert result.problems == []


def test_elapsed_time_uses_first_column(tmp_path):
    [run] = read(tmp_path, [row(elapsed="1800", elapsed2="1234")]).runs
    assert run.duration_s == 1800


def test_thousands_separators_ignored(tmp_path):
    [run] = read(tmp_path, [row(elapsed="1,234", meters="12,345.6")]).runs
    assert run.duration_s == 1234
    assert run.distance_m == pytest.approx(12345.6)


def test_empty_name_uses_line_number(tmp_path):
    result = read(tmp_path, [row(), row(name="", date="not a date")])
    assert result.problems == [
        "activities.csv line 3 ('line 3'): Could not read the date 'not a date'."
    ]


def test_runs_sorted_oldest_first(tmp_path):
    folder = tmp_path / "export"
    write_csv(
        folder,
        [
            row(name="b", date="Jan 9, 2026, 7:00:00 AM"),
            row(name="a", date="Jan 2, 2026, 7:00:00 AM"),
            row(name="c", date="Feb 1, 2026, 7:00:00 AM"),
        ],
    )
    assert [r.name for r in load(folder).runs] == ["a", "b", "c"]


# --------------------------------------------------------------------------
# Tests 12 - 19: File/path errors stop the load
# --------------------------------------------------------------------------


def test_not_a_folder(tmp_path):
    with pytest.raises(MetricsError, match="is not a folder"):
        load(tmp_path / "nope")


def test_file_instead_of_folder(tmp_path):
    path = write_csv(tmp_path / "export", [row()])
    with pytest.raises(MetricsError, match="is not a folder"):
        load(path)


def test_no_activities_csv(tmp_path):
    with pytest.raises(
        MetricsError,
        match="No activities.csv found in .* Point sweatsheet "
        "at the unzipped Strava export folder",
    ):
        load(tmp_path)


def test_unreadable_not_utf8(tmp_path):
    folder = tmp_path / "export"
    folder.mkdir()
    (folder / "activities.csv").write_bytes(b"Activity Date,\xe9\xff\xfe\n")
    with pytest.raises(MetricsError, match="Could not read activities.csv"):
        load(folder)


def test_empty_file(tmp_path):
    folder = tmp_path / "export"
    folder.mkdir()
    (folder / "activities.csv").write_text("")
    with pytest.raises(MetricsError, match="activities.csv is empty"):
        load(folder)


@pytest.mark.parametrize(
    "column", ["Activity Date", "Activity Type", "Elapsed Time", "Distance"]
)
def test_missing_required_column(tmp_path, column):
    header = [c for c in HEADER if c != column]
    folder = tmp_path / "export"
    write_csv(folder, [], header=header)
    with pytest.raises(MetricsError) as exc:
        load(folder)
    assert str(exc.value) == (
        "activities.csv does not look like a Strava export "
        f"(missing columns: {column})."
    )


def test_no_runs(tmp_path):
    folder = tmp_path / "export"
    write_csv(folder, [row(kind="Ride"), row(kind="Swim")])
    with pytest.raises(
        MetricsError,
        match="No runs found in .* Only activities with Activity Type Run are counted",
    ):
        load(folder)


def test_header_only_has_no_runs(tmp_path):
    folder = tmp_path / "export"
    write_csv(folder, [])
    with pytest.raises(MetricsError, match="No runs found"):
        load(folder)


# --------------------------------------------------------------------------
# Tests 20 - 24: Entry error: a bad row is skipped with error message
# --------------------------------------------------------------------------


def test_bad_date(tmp_path):
    result = read(
        tmp_path, [row(name="Good Run"), row(date="Nov 31, 2026, 12:01:22 PM")]
    )
    assert [r.name for r in result.runs] == ["Good Run"]
    assert result.problems == [
        "activities.csv line 3 ('Morning Run'): "
        "Could not read the date 'Nov 31, 2026, 12:01:22 PM'."
    ]


def test_line_numbers_count_the_header(tmp_path):
    rows = [row(name=f"run {i}") for i in range(12)] + [row(date="bad")]
    result = read(tmp_path, rows)
    assert len(result.problems) == 1
    assert result.problems[0].startswith("activities.csv line 14 ('Morning Run'):")


@pytest.mark.parametrize(
    "changes",
    [
        {"elapsed": ""},
        {"elapsed": "abc"},
        {"km": "", "meters": ""},
        {"km": "far", "meters": "far"},
    ],
)
def test_missing_or_non_numeric_distance_or_time(tmp_path, changes):
    result = read(tmp_path, [row(name="Good Run"), row(**changes)])
    assert [r.name for r in result.runs] == ["Good Run"]
    assert len(result.problems) == 1
    assert result.problems[0].endswith("distance or elapsed time is missing.")


@pytest.mark.parametrize(
    "changes, ending",
    [
        ({"meters": "-5"}, "Run 'Morning Run': distance cannot be negative."),
        ({"elapsed": "-60"}, "Run 'Morning Run': duration cannot be negative."),
        ({"meters": "nan"}, "Run 'Morning Run': distance is not a valid number."),
        ({"elapsed": "inf"}, "Run 'Morning Run': duration is not a valid number."),
    ],
)
def test_negative_nan_infinite(tmp_path, changes, ending):
    result = read(tmp_path, [row(name="Good Run"), row(**changes)])
    assert [r.name for r in result.runs] == ["Good Run"]
    assert len(result.problems) == 1
    assert result.problems[0].endswith(ending)


def test_zero_distance_run_is_kept(tmp_path):
    [run] = read(tmp_path, [row(km="0", meters="0")]).runs
    assert run.distance_m == 0
    assert run.pace_s_per_mile is None


# --------------------------------------------------------------------------
# Tests 25 - 27: Minor errors: Ignored silently
# --------------------------------------------------------------------------


def test_blank_lines_ignored(tmp_path):
    result = read(tmp_path, [row(), [], ["", "  ", ""], row()])
    assert len(result.runs) == 2
    assert result.problems == []


def test_short_row_ignored(tmp_path):
    # Too short to reach the Activity Type column: not a run, no crash.
    result = read(tmp_path, [row(), [DATE, "Cut off"]])
    assert len(result.runs) == 1
    assert result.problems == []


def test_bom_header(tmp_path):
    # Some files start with an invisible byte-order mark (BOM) before
    # "Activity Date"; the header must still be recognized.
    folder = tmp_path / "export"
    path = write_csv(folder, [row()])
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    assert len(load(folder).runs) == 1


# --------------------------------------------------------------------------
# Tests 28 - 29: Date/time value helpers
# --------------------------------------------------------------------------


def test_parse_strava_date_single_digit_day_and_pm():
    assert parser.parse_strava_date(" Jan 5, 2026, 1:02:03 PM ") == datetime(
        2026, 1, 5, 13, 2, 3
    )


def test_parse_strava_date_rejects_other_formats():
    with pytest.raises(MetricsError, match="Could not read the date '2026-01-05'"):
        parser.parse_strava_date("2026-01-05")
