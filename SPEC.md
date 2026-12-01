# sweatsheet — SPEC

## 1. Overview
## 1. Overview

**User:** Emily Michelsen, a runner who records her runs on Strava.

**Need:** her weekly and monthly mileage, her pace trend, and a warning when her weekly mileage jumps too fast, from her own Strava export, in a CSV and chart she can keep, without copying numbers by hand or paying for a subscription.

**What sweatsheet does:**
- **Read:** the runs in a Strava export (activities.csv, plus GPX/FIT files with `--gps`), skipping broken rows or files instead of crashing.
- **Analyze:** distance, time and pace per run; weekly and monthly totals (miles, runs, longest run); pace trend; a warning when weekly mileage jumps.
- **Output:** a printed summary, a CSV, and a PNG chart, from a command-line tool.
**User:** Emily Michelsen, a runner who records her runs on Strava.

**Need:** her weekly and monthly mileage, her pace trend, and a warning when her weekly mileage jumps too fast, from her own Strava export, in a CSV and chart she can keep, without copying numbers by hand or paying for a subscription.

**What sweatsheet does:**
- **Read:** the runs in a Strava export (activities.csv, plus GPX/FIT files with `--gps`), skipping broken rows or files instead of crashing.
- **Analyze:** distance, time and pace per run; weekly and monthly totals (miles, runs, longest run); pace trend; a warning when weekly mileage jumps.
- **Output:** a printed summary, a CSV, and a PNG chart, from a command-line tool.

## 2. Input

Reading is done in `parser.py` (activities.csv) and `gps.py` (GPX/FIT files). The command line calls `load_export(folder, read_gps)`, which returns the runs (oldest first), `problems` (skipped rows) and `notes` (GPS file warnings).

### Folder and files

The input is one folder: the unzipped Strava export, with activities.csv directly inside it.

| File | Status |
| --- | --- |
| activities.csv | Required, always read |
| GPX (.gpx, .gpx.gz) and FIT (.fit, .fit.gz) in activities/ | Read only with `--gps` (or `--compare`). FIT needs garmin-fit-sdk, installed with sweatsheet. A file beside activities.csv is also found. |
| anything else (e.g. .tcx) | Not supported; the run keeps its CSV distance |

**GPS distance** (haversine along the file's points) is stored as `gps_distance_m`, separate from the CSV distance, and is used only by `--compare`. Totals, pace and warnings always use the CSV distance. Reading the files is slow (about a minute for ~800 runs), so it is off by default.

## 2. Input

Reading is done in `parser.py` (activities.csv) and `gps.py` (GPX/FIT files). The command line calls `load_export(folder, read_gps)`, which returns the runs (oldest first), `problems` (skipped rows) and `notes` (GPS file warnings).

### Folder and files

The input is one folder: the unzipped Strava export, with activities.csv directly inside it.

| File | Status |
| --- | --- |
| activities.csv | Required, always read |
| GPX (.gpx, .gpx.gz) and FIT (.fit, .fit.gz) in activities/ | Read only with `--gps` (or `--compare`). FIT needs garmin-fit-sdk, installed with sweatsheet. A file beside activities.csv is also found. |
| anything else (e.g. .tcx) | Not supported; the run keeps its CSV distance |

**GPS distance** (haversine along the file's points) is stored as `gps_distance_m`, separate from the CSV distance, and is used only by `--compare`. Totals, pace and warnings always use the CSV distance. Reading the files is slow (about a minute for ~800 runs), so it is off by default.

### Which activities count as runs

Activity Type must be exactly `Run` (surrounding spaces ignored, case matters; see `RUN_TYPES`). Everything else is skipped silently, including Trail Run and Virtual Run.

### Columns used


Activity Type must be exactly `Run` (surrounding spaces ignored, case matters; see `RUN_TYPES`). Everything else is skipped silently, including Trail Run and Virtual Run.

### Columns used

| Column | Used for |
| --- | --- |
| Activity Date | start time, as written (UTC), e.g. "Nov 3, 2026, 12:01:22 PM". Converted to local time by the command line (Section 5). |
| Activity Type | run or not |
| Activity Name | the run's name in messages ("line N" if empty) |
| Distance (2nd column) | distance in meters |
| Distance (1st column) | fallback if the 2nd is empty or not a number: km × 1000 |
| Elapsed Time (1st column) | duration in seconds, including pauses |
| Filename | the run's GPX/FIT file (only with `--gps`) |

Strava repeats the Distance and Elapsed Time headers, so columns are told apart by position. Thousands separators (1,234) are ignored.

### Errors

**Whole-file problems stop the program** with one `error:` line on stderr and exit code 1:

| --- | --- |
| Activity Date | start time, as written (UTC), e.g. "Nov 3, 2026, 12:01:22 PM". Converted to local time by the command line (Section 5). |
| Activity Type | run or not |
| Activity Name | the run's name in messages ("line N" if empty) |
| Distance (2nd column) | distance in meters |
| Distance (1st column) | fallback if the 2nd is empty or not a number: km × 1000 |
| Elapsed Time (1st column) | duration in seconds, including pauses |
| Filename | the run's GPX/FIT file (only with `--gps`) |

Strava repeats the Distance and Elapsed Time headers, so columns are told apart by position. Thousands separators (1,234) are ignored.

### Errors

**Whole-file problems stop the program** with one `error:` line on stderr and exit code 1:

| Situation | Message |
| --- | --- |
| folder missing or not a folder | folder not found: ... (checked by the command line before reading starts) |
| no activities.csv | No activities.csv found in ... Point sweatsheet at the unzipped Strava export folder. |
| file can't be read (permission, not UTF-8) | Could not read activities.csv: ... |
| file is empty | activities.csv is empty. |
| --- | --- |
| folder missing or not a folder | folder not found: ... (checked by the command line before reading starts) |
| no activities.csv | No activities.csv found in ... Point sweatsheet at the unzipped Strava export folder. |
| file can't be read (permission, not UTF-8) | Could not read activities.csv: ... |
| file is empty | activities.csv is empty. |
| a required column is missing (Activity Date, Activity Type, Elapsed Time, Distance) | activities.csv does not look like a Strava export (missing columns: ...). |
| no runs | No runs found in ... Only activities with Activity Type Run are counted. |

**A bad row is skipped** with one warning; the other rows are used and the exit code stays 0. Line numbers count the header as line 1:

`warning: skipped activities.csv line 14 ('Morning Run'): Could not read the date 'Nov 31, 2026, 12:01:22 PM'.`

| no runs | No runs found in ... Only activities with Activity Type Run are counted. |

**A bad row is skipped** with one warning; the other rows are used and the exit code stays 0. Line numbers count the header as line 1:

`warning: skipped activities.csv line 14 ('Morning Run'): Could not read the date 'Nov 31, 2026, 12:01:22 PM'.`

| Situation | Message ends with |
| --- | --- |
| date not in Strava's format | Could not read the date '...'. |
| distance or elapsed time empty or not a number | distance or elapsed time is missing. |
| distance or elapsed time negative, NaN or infinite | Run '...': distance cannot be negative. (or "is not a valid number"; same for duration) |

**A bad GPS file does not skip the run** (only with `--gps`): the run keeps its CSV distance and one `warning:` note is printed, exit code 0. One note per damaged or invalid file, per unsupported file type, or per path outside the export folder; one note in total for missing files or a missing Filename column.

**Ignored silently:** blank lines, non-runs, rows too short to have an Activity Type, runs with no Filename, and files with no GPS points (e.g. indoor runs).
| --- | --- |
| date not in Strava's format | Could not read the date '...'. |
| distance or elapsed time empty or not a number | distance or elapsed time is missing. |
| distance or elapsed time negative, NaN or infinite | Run '...': distance cannot be negative. (or "is not a valid number"; same for duration) |

**A bad GPS file does not skip the run** (only with `--gps`): the run keeps its CSV distance and one `warning:` note is printed, exit code 0. One note per damaged or invalid file, per unsupported file type, or per path outside the export folder; one note in total for missing files or a missing Filename column.

**Ignored silently:** blank lines, non-runs, rows too short to have an Activity Type, runs with no Filename, and files with no GPS points (e.g. indoor runs).

## 3. Data model
## 3. Data model

Shared types are in `models.py`. Distances are in **meters** and durations in **seconds**; miles and pace are derived.
Shared types are in `models.py`. Distances are in **meters** and durations in **seconds**; miles and pace are derived.

**TrackPoint:** one GPS sample.
**TrackPoint:** one GPS sample.

| Field | Type | Notes |
| --- | --- | --- |
| lat | float | degrees, -90..90 |
| lon | float | degrees, -180..180 |
| time | datetime or None | timestamp |
| --- | --- | --- |
| lat | float | degrees, -90..90 |
| lon | float | degrees, -180..180 |
| time | datetime or None | timestamp |

**RunRecord:** one run. Frozen and validated when created.
**RunRecord:** one run. Frozen and validated when created.

| Field | Type | Notes |
| --- | --- | --- |
| --- | --- | --- |
| start | datetime | when the run began |
| distance_m | float | CSV distance in meters, >= 0 |
| duration_s | float | elapsed seconds, >= 0 |
| source | str | e.g. "csv", "gpx" (default "unknown") |
| name | str | activity title or file name (optional) |
| gps_distance_m | float or None | GPS distance in meters (haversine along the activity file's points), >= 0. None if not read (no `--gps`), the run has no file, or the file has no GPS points (e.g. an indoor run). Not used for totals, pace or warnings. |

Derived: `run_date` (date of start), `distance_miles` (distance_m / 1609.344), `gps_distance_miles` (the same for gps_distance_m, None if it is None), `pace_s_per_mile` (seconds per mile, None if distance is 0).
| distance_m | float | CSV distance in meters, >= 0 |
| duration_s | float | elapsed seconds, >= 0 |
| source | str | e.g. "csv", "gpx" (default "unknown") |
| name | str | activity title or file name (optional) |
| gps_distance_m | float or None | GPS distance in meters (haversine along the activity file's points), >= 0. None if not read (no `--gps`), the run has no file, or the file has no GPS points (e.g. an indoor run). Not used for totals, pace or warnings. |

Derived: `run_date` (date of start), `distance_miles` (distance_m / 1609.344), `gps_distance_miles` (the same for gps_distance_m, None if it is None), `pace_s_per_mile` (seconds per mile, None if distance is 0).

Validation raises MetricsError: start must be a datetime; distances (including gps_distance_m when set) and duration must be finite and not negative.
Validation raises MetricsError: start must be a datetime; distances (including gps_distance_m when set) and duration must be finite and not negative.

**PeriodSummary:** one row of the weekly or monthly summary.
**PeriodSummary:** one row of the weekly or monthly summary.

| Field | Type | Notes |
| --- | --- | --- |
| period_start | date | the Monday, or the 1st of the month |
| total_miles | float | sum of run distances |
| run_count | int | number of runs |
| longest_run_miles | float | longest run, 0.0 if none |
| avg_pace_s_per_mile | float or None | distance-weighted pace; None if no miles |
| --- | --- | --- |
| period_start | date | the Monday, or the 1st of the month |
| total_miles | float | sum of run distances |
| run_count | int | number of runs |
| longest_run_miles | float | longest run, 0.0 if none |
| avg_pace_s_per_mile | float or None | distance-weighted pace; None if no miles |

`avg_pace` gives the same pace as m:ss, or `--` if none.
`avg_pace` gives the same pace as m:ss, or `--` if none.

**JumpWarning:** one weekly-mileage warning.
**JumpWarning:** one weekly-mileage warning.

| Field | Type | Notes |
| --- | --- | --- |
| week_start | date | Monday of the week that jumped |
| previous_miles | float | the baseline miles |
| current_miles | float | miles this week |
| pct_increase | float | 0.5 means +50% |
| message | str | text shown to the user |
| baseline_weeks | int | weeks averaged for the baseline (default 1) |
| --- | --- | --- |
| week_start | date | Monday of the week that jumped |
| previous_miles | float | the baseline miles |
| current_miles | float | miles this week |
| pct_increase | float | 0.5 means +50% |
| message | str | text shown to the user |
| baseline_weeks | int | weeks averaged for the baseline (default 1) |

**MetricsError:** a ValueError for bad input; its message is shown to the user as is.
**MetricsError:** a ValueError for bad input; its message is shown to the user as is.

## 4. Calculations
## 4. Calculations

All in `metrics.py`.

**Distance:** haversine distance between consecutive GPS points, summed in order. Earth radius 6,371,008.8 m; 1609.344 m per mile. No smoothing of GPS noise.

**Duration:** from the first to the last GPS timestamp, including pauses. (For runs read from activities.csv, Elapsed Time is used.)

**Pace:** duration / distance, in seconds per mile, shown as m:ss rounded to the nearest second (487.0 s → 8:07), or `--` if none. A zero-distance run has no pace. Weekly and monthly pace is **distance-weighted**: total time / total miles. Example: 1 mi at 8:00 + 3 mi at 10:00 = 9:30, not 9:00.

**Weeks and months:**
- A week is Monday–Sunday (ISO); a month is a calendar month.
- A run belongs to the period containing its start date. `metrics.py` does not convert time zones; the command line converts each start from UTC to local time first (Section 5).
- Empty periods between the first and last run are zero-mile rows (`fill_gaps=True`, default). No runs gives an empty summary.

**Pace trend:**
- Slope of a least-squares line through each period's pace, in seconds per mile per period. Periods with no pace are skipped; fewer than 2 gives no slope.
- Below -2 is "getting faster", above +2 "getting slower", otherwise "holding steady"; no slope gives "not enough data to see a pace trend yet".
- Rolling pace: mean pace of the last N periods with a pace (default 4).

**Weekly mileage warning:**
- A week warns when its miles are **more than 30%** above its baseline (`WEEKLY_JUMP_THRESHOLD = 0.30`). Exactly +30% does not warn. A decrease never warns.
- Baseline: last week's miles, or with `baseline_weeks = N`, the average of the previous N weeks (rest weeks count as 0).
- No warning if the baseline is 0, or below `min_previous_miles` (10 by default in the command line), which ignores jumps from very light weeks like 5 → 8 mi.
- Examples: 20 → 30 mi (+50%) warns; 20 → 25 mi (+25%) does not.
- Why these defaults: on Emily's 246 weeks, the earlier rule (more than 10% over last week, no minimum) flagged 95 weeks (39%). 30% with a 10-mile minimum flags 34 (14%) and still catches real jumps like 21.8 → 34.6 mi. See `sweep.py`.
- Message: "Heads up! Week of Jan 12: 30.0 mi is 50% more than the week before (20.0 mi). Big jumps in weekly mileage can raise injury risk, so consider building up more gradually."

### Duration

•       Elapsed seconds from the first trackpoint's timestamp to the last one's. Paused time is included.

### Pace

•       Pace \= duration / distance, in seconds per mile.

•       Shown as m:ss per mile, rounded to the nearest second (e.g. 487.0 s becomes 8:07). No pace is shown as \--.

•       A run with zero distance has no pace (None).

•       The pace of a week or month is **distance-weighted**: total time of the runs that covered distance divided by their total miles. It is not the average of the individual run paces. Example: 1 mi at 8:00 plus 3 mi at 10:00 gives 9:30, not 9:00.

**Weeks and months:**
- A week is Monday–Sunday (ISO); a month is a calendar month.
- A run belongs to the period containing its start date. `metrics.py` does not convert time zones; the command line converts each start from UTC to local time first (Section 5).
- Empty periods between the first and last run are zero-mile rows (`fill_gaps=True`, default). No runs gives an empty summary.

**Pace trend:**
- Slope of a least-squares line through each period's pace, in seconds per mile per period. Periods with no pace are skipped; fewer than 2 gives no slope.
- Below -2 is "getting faster", above +2 "getting slower", otherwise "holding steady"; no slope gives "not enough data to see a pace trend yet".
- Rolling pace: mean pace of the last N periods with a pace (default 4).

### Weekly mileage warning

•       A week triggers a warning when its miles are **more than 10%** above the previous week's (WEEKLY\_JUMP\_THRESHOLD \= 0.10). Exactly \+10% does not warn.

•       20 to 30 miles (+50%) warns. 20 to 21 miles (+5%) does not. A decrease never warns.

•       If the previous week has 0 miles there is no baseline, so there is no warning.

•       Optional min\_previous\_miles ignores jumps from very light weeks (default 0, so off).

•       Message format: Heads up\! Week of Jan 12: 30.0 mi is 50% more than the week before (20.0 mi). Big jumps in weekly mileage can raise injury risk, so consider building up more gradually.

### Invalid input

Each of these raises MetricsError with a readable message instead of crashing:

| Situation | Message starts with |
| --- | --- |
| fewer than 2 GPS points | Need at least 2 GPS trackpoints |
| a point without a timestamp | GPS trackpoints are missing timestamps. |
| mixed time-zone-aware and naive times | GPS timestamps mix timezone-aware and naive times. |
| timestamps don't increase | GPS timestamps do not move forward in time. |
| latitude outside -90..90 | Latitude ... is out of range |
| longitude outside -180..180 | Longitude ... is out of range |
| pace of a zero-distance run | Pace is undefined for a run with zero distance. |
| negative, NaN or infinite distance or duration | Run '<name>': distance ... or duration ... |
| period not week or month | period must be 'week' or 'month'. |
| --- | --- |
| fewer than 2 GPS points | Need at least 2 GPS trackpoints |
| a point without a timestamp | GPS trackpoints are missing timestamps. |
| mixed time-zone-aware and naive times | GPS timestamps mix timezone-aware and naive times. |
| timestamps don't increase | GPS timestamps do not move forward in time. |
| latitude outside -90..90 | Latitude ... is out of range |
| longitude outside -180..180 | Longitude ... is out of range |
| pace of a zero-distance run | Pace is undefined for a run with zero distance. |
| negative, NaN or infinite distance or duration | Run '<name>': distance ... or duration ... |
| period not week or month | period must be 'week' or 'month'. |

## 5. Command line
## 5. Command line

In `cli.py`: reads the export (`parser.py`), summarizes it (`metrics.py`), prints a table, and can save a CSV and a chart (`plot.py`).
In `cli.py`: reads the export (`parser.py`), summarizes it (`metrics.py`), prints a table, and can save a CSV and a chart (`plot.py`).

`sweatsheet FOLDER [options]`
`sweatsheet FOLDER [options]`

| Option | Meaning | Default |
| --- | --- | --- |
| FOLDER | Strava export folder | required |
| `--monthly` | group by month instead of week | weekly |
| `--out FILE.csv` | save every period as a CSV | off |
| `--plot FILE.png` | save a bar chart | off |
| `--last N` | recent periods to print and chart (at least 1) | 12 |
| `--year YYYY` | one year instead of the recent periods | off |
| `--timezone ZONE` | time zone for days and weeks, e.g. America/Los_Angeles | this computer's |
| `--threshold X` | warn above this fraction over the baseline | 0.30 |
| `--min-previous-miles M` | no warning when the baseline is below M (0 = off) | 10 |
| `--baseline-weeks N` | baseline = average of the previous N weeks | 1 |
| `--gps` | also read GPX/FIT files (slow) | off |
| `--compare` | show each run's CSV vs GPS distance (turns on `--gps`) | off |
| `--compare-out FILE.csv` | save the comparison for all runs (turns on `--gps`) | off |
| --- | --- | --- |
| FOLDER | Strava export folder | required |
| `--monthly` | group by month instead of week | weekly |
| `--out FILE.csv` | save every period as a CSV | off |
| `--plot FILE.png` | save a bar chart | off |
| `--last N` | recent periods to print and chart (at least 1) | 12 |
| `--year YYYY` | one year instead of the recent periods | off |
| `--timezone ZONE` | time zone for days and weeks, e.g. America/Los_Angeles | this computer's |
| `--threshold X` | warn above this fraction over the baseline | 0.30 |
| `--min-previous-miles M` | no warning when the baseline is below M (0 = off) | 10 |
| `--baseline-weeks N` | baseline = average of the previous N weeks | 1 |
| `--gps` | also read GPX/FIT files (slow) | off |
| `--compare` | show each run's CSV vs GPS distance (turns on `--gps`) | off |
| `--compare-out FILE.csv` | save the comparison for all runs (turns on `--gps`) | off |

**Time zones:** Strava stores UTC. sweatsheet assumes all runs are in one time zone: this computer's, or `--timezone`. Runs recorded elsewhere (e.g. while traveling) may land on a different day or week.

**Screen output:** runs read; a table (Start, Miles, Runs, Longest, Pace) with `!` on jump weeks; the pace trend; warnings for the periods shown (weekly only). With `--compare`: CSV and GPS miles per run, `*` where they differ by more than 2%, and overall differences.
**Time zones:** Strava stores UTC. sweatsheet assumes all runs are in one time zone: this computer's, or `--timezone`. Runs recorded elsewhere (e.g. while traveling) may land on a different day or week.

**Screen output:** runs read; a table (Start, Miles, Runs, Longest, Pace) with `!` on jump weeks; the pace trend; warnings for the periods shown (weekly only). With `--compare`: CSV and GPS miles per run, `*` where they differ by more than 2%, and overall differences.

**CSV columns:** `period_start, total_miles, run_count, longest_run_miles, avg_pace, warning` — every period, oldest first, even with `--last` or `--year`; `warning` is `yes` or empty.

**Comparison CSV columns:** `date, name, csv_miles, gps_miles, diff_miles, diff_percent`.
**CSV columns:** `period_start, total_miles, run_count, longest_run_miles, avg_pace, warning` — every period, oldest first, even with `--last` or `--year`; `warning` is `yes` or empty.

**Comparison CSV columns:** `date, name, csv_miles, gps_miles, diff_miles, diff_percent`.

**Chart:** one bar per period, titled "Recent - Weekly Mileage" or "<year> - Weekly Mileage" (Monthly with `--monthly`). Gray bars are normal; white striped bars are jumps. The legend states the rule used, e.g. "Mileage jump (more than 30%)" or "(more than 25% above 4-week average)". No color, so it prints clearly in black and white.
**Chart:** one bar per period, titled "Recent - Weekly Mileage" or "<year> - Weekly Mileage" (Monthly with `--monthly`). Gray bars are normal; white striped bars are jumps. The legend states the rule used, e.g. "Mileage jump (more than 30%)" or "(more than 25% above 4-week average)". No color, so it prints clearly in black and white.

**Errors:** one line on stderr, no traceback.
**Errors:** one line on stderr, no traceback.

| Situation | Output | Exit |
| --- | --- | --- |
| success | summary | 0 |
| bad row | warning: skipped activities.csv line N ('name'): ... | 0 |
| bad or missing GPS file (`--gps`) | warning: ... (run keeps its CSV distance) | 0 |
| Situation | Output | Exit |
| --- | --- | --- |
| success | summary | 0 |
| bad row | warning: skipped activities.csv line N ('name'): ... | 0 |
| bad or missing GPS file (`--gps`) | warning: ... (run keeps its CSV distance) | 0 |
| folder missing | error: folder not found: ... | 1 |
| no activities.csv | error: No activities.csv found in ... | 1 |
| no runs | error: No runs found in ... | 1 |
| `--year` with no runs | error: no runs in YYYY | 1 |
| other file errors | see Section 2 | 1 |
| bad option (`--last 0`, negative `--threshold`, `--baseline-weeks 0`) | usage message | 2 |
| unknown time zone | sweatsheet: error: unknown time zone: ... | 2 |

## 6. Tests

Run with `uv run pytest`.

### Distance and pace (test_metrics.py)

| Test | Checks |
| --- | --- |
| test_haversine_one_degree_at_equator | 1° of longitude at the equator ≈ 111,195 m (within 0.1%) |
| test_three_point_gpx_distance_and_pace | 3 points: 2223.9 m (1.3819 mi) in 1200 s, pace 14:28 |
| test_pace_exact_mile | 1609.344 m in 480 s → 8:00 |
| test_format_pace_rounds_and_handles_none | 479.6 s → 8:00; no pace → `--` |
| no activities.csv | error: No activities.csv found in ... | 1 |
| no runs | error: No runs found in ... | 1 |
| `--year` with no runs | error: no runs in YYYY | 1 |
| other file errors | see Section 2 | 1 |
| bad option (`--last 0`, negative `--threshold`, `--baseline-weeks 0`) | usage message | 2 |
| unknown time zone | sweatsheet: error: unknown time zone: ... | 2 |

## 6. Tests

Run with `uv run pytest`.

### Distance and pace (test_metrics.py)

| Test | Checks |
| --- | --- |
| test_haversine_one_degree_at_equator | 1° of longitude at the equator ≈ 111,195 m (within 0.1%) |
| test_three_point_gpx_distance_and_pace | 3 points: 2223.9 m (1.3819 mi) in 1200 s, pace 14:28 |
| test_pace_exact_mile | 1609.344 m in 480 s → 8:00 |
| test_format_pace_rounds_and_handles_none | 479.6 s → 8:00; no pace → `--` |

### Aggregation

| Test | Checks |
| --- | --- |
| test_weekly_totals_counts_and_longest | Monday–Sunday weeks: miles, run count, longest run |
| test_monthly_totals | grouping by calendar month, across a month boundary |
| test_gap_weeks_are_filled_with_zero | empty weeks are zero rows; `fill_gaps=False` drops them |
| test_period_pace_is_distance_weighted | 1 mi at 8:00 + 3 mi at 10:00 → 9:30 |
| test_empty_input_gives_empty_summary | no runs → empty list |
| Test | Checks |
| --- | --- |
| test_weekly_totals_counts_and_longest | Monday–Sunday weeks: miles, run count, longest run |
| test_monthly_totals | grouping by calendar month, across a month boundary |
| test_gap_weeks_are_filled_with_zero | empty weeks are zero rows; `fill_gaps=False` drops them |
| test_period_pace_is_distance_weighted | 1 mi at 8:00 + 3 mi at 10:00 → 9:30 |
| test_empty_input_gives_empty_summary | no runs → empty list |

### Weekly mileage warning

| Test | Checks |
| --- | --- |
| test_20_to_30_warns | 20 → 30 mi gives one warning, +50% |
| test_20_to_25_does_not_warn | 20 → 25 mi (+25%, under the 30% threshold) gives none |
| test_exactly_at_threshold_does_not_warn | 20 → 26 mi (exactly +30%) gives none |
| test_decrease_does_not_warn | 30 → 10 mi gives none |
| test_zero_previous_week_does_not_crash_or_warn | after a 0-mile week: no warning, no crash |
| Test | Checks |
| --- | --- |
| test_20_to_30_warns | 20 → 30 mi gives one warning, +50% |
| test_20_to_25_does_not_warn | 20 → 25 mi (+25%, under the 30% threshold) gives none |
| test_exactly_at_threshold_does_not_warn | 20 → 26 mi (exactly +30%) gives none |
| test_decrease_does_not_warn | 30 → 10 mi gives none |
| test_zero_previous_week_does_not_crash_or_warn | after a 0-mile week: no warning, no crash |

### Pace trend

| Test | Checks |
| --- | --- |
| test_pace_trend_faster_slower_steady | slope sign, size (-30 s/mi per week) and labels; one week → no slope |
| test_rolling_pace_window | averages the last N periods |
| Test | Checks |
| --- | --- |
| test_pace_trend_faster_slower_steady | slope sign, size (-30 s/mi per week) and labels; one week → no slope |
| test_rolling_pace_window | averages the last N periods |

### Invalid input
### Invalid input

| Test | Checks |
| --- | --- |
| test_single_trackpoint_gives_clear_error | one point → MetricsError |
| test_empty_track_gives_clear_error | no points → MetricsError |
| test_missing_timestamps_gives_clear_error | points without times → MetricsError |
| test_backwards_timestamps_give_clear_error | times going backwards → MetricsError |
| test_bad_coordinates_give_clear_error | latitude 95 → MetricsError |
| test_zero_distance_run_has_no_pace_but_is_valid | valid run with no pace; asking for pace raises |
| test_negative_or_nan_values_rejected | negative or NaN distance rejected |
| Test | Checks |
| --- | --- |
| test_single_trackpoint_gives_clear_error | one point → MetricsError |
| test_empty_track_gives_clear_error | no points → MetricsError |
| test_missing_timestamps_gives_clear_error | points without times → MetricsError |
| test_backwards_timestamps_give_clear_error | times going backwards → MetricsError |
| test_bad_coordinates_give_clear_error | latitude 95 → MetricsError |
| test_zero_distance_run_has_no_pace_but_is_valid | valid run with no pace; asking for pace raises |
| test_negative_or_nan_values_rejected | negative or NaN distance rejected |

### Command line (test_cli.py)
### Command line (test_cli.py)

| Test | Checks |
| --- | --- |
| test_help_works | `--help` exits 0 |
| test_csv_has_right_columns_and_values | CSV columns in order; 20 mi week; a ride is ignored; pace 9:00 |
| test_jump_warning_is_printed_and_saved | 20 → 30 mi prints a 50% warning and writes `yes` |
| test_monthly | `--monthly` gives one 50 mi January row |
| test_late_sunday_run_stays_in_sunday_week | with `--timezone America/New_York`, Mon 2 AM UTC (Sun 9 PM) is in Sunday's week |
| test_timezone_utc_keeps_monday | with `--timezone UTC`, the same run starts the next week |
| test_unknown_timezone_exits_2 | `--timezone Mars/Olympus` exits 2 |
| test_plot_makes_a_png | `--plot` creates a PNG |
| test_legend_shows_real_threshold | legend says 10%, 30%, or "25% above 4-week average" |
| test_missing_folder_gives_error | missing folder exits 1 |
| test_no_runs_gives_error | only rides exits 1 |
| test_bad_row_is_skipped | bad row warns; other runs still read |
| test_last_must_be_positive | `--last 0` exits 2 |
| test_year_shows_only_that_year | `--year 2026` shows only 2026; CSV keeps every week |
| test_year_with_no_runs_gives_error | `--year 2019` exits 1 |

### GPX files (test_gps.py)

| Test | Checks |
| --- | --- |
| test_three_point_gpx_distance_and_times | 3 points: 2223.9 m; times read as UTC |
| test_gpx_segments_are_joined_in_order | 2 segments (a pause): the gap is counted as a straight line |
| test_gpx_without_namespace_or_times | plain `<gpx>` with no times still gives 1111.95 m |
| test_gpx_gz_is_read | `.gpx.gz` → same 2223.9 m |
| test_unreadable_time_is_just_none | bad `<time>` → time is None, no error |
| test_empty_gpx_gives_clear_error | empty file → "is empty" |
| test_malformed_gpx_gives_clear_error | cut-off XML → "not valid GPX" |
| test_xml_that_is_not_gpx_gives_clear_error | HTML → "does not look like a GPX" |
| test_gpx_without_points_means_no_gps | no points → NoGpsError (not a problem) |
| test_single_point_has_no_distance | 1 point → NoGpsError, "fewer than 2" |
| test_gpx_bad_coordinates_give_clear_errors | lat `abc` → "no valid lat/lon"; latitude 95 → "Latitude" |
| test_damaged_gz_gives_clear_error | not gzip, or cut off → "could not be unzipped" |
| test_unsupported_file_types | `.tcx`, `.tcx.gz`, no extension → "not supported" |
| test_missing_file | missing file → FileNotFoundError |

### FIT files

Skipped if garmin-fit-sdk is not installed (except the last test).

| Test | Checks |
| --- | --- |
| test_three_point_fit_matches_gpx | same 3 points as FIT → 2223.9 m, degrees and times correct |
| test_fit_gz_is_read | `.fit.gz` → 2223.9 m |
| test_fit_samples_without_a_fix_are_skipped | a sample with no GPS fix is left out |
| test_fit_without_any_gps_means_no_gps | treadmill file → NoGpsError |
| test_bad_fit_files_give_clear_errors | truncated, bit flipped → "damaged"; not FIT → "not a FIT file"; empty → "is empty" |
| test_fit_without_the_library_is_reported_not_crashed | no garmin-fit-sdk → UnsupportedTrackError naming the package |

### GPS distance on a run

| Test | Checks |
| --- | --- |
| test_gps_distance_defaults_to_none_and_converts_to_miles | no GPS → None; 1609.344 m → 1.0 mi; CSV distance untouched |
| test_bad_gps_distance_is_rejected | negative or NaN GPS distance → MetricsError |

### Loading GPS files

| Test | Checks |
| --- | --- |
| test_csv_distance_is_kept_and_gps_distance_is_added | CSV distance kept, GPS distance added, no notes |
| test_fit_gz_file_is_used_by_the_loader | `.fit.gz` listed in Filename is read |
| test_run_without_a_filename_is_not_an_error | empty Filename → no GPS, no note |
| test_file_with_no_gps_is_not_an_error | GPX with no points → no GPS, no note |
| test_indoor_fit_is_not_an_error | indoor FIT → no GPS, no note |
| test_missing_files_are_reported_once_and_runs_are_kept | 3 missing files → 3 runs kept, 1 note |
| test_damaged_file_keeps_the_run_with_its_csv_distance | damaged GPX → run kept with CSV distance, 1 note naming it |
| test_unsupported_types_are_reported_once_per_kind | 2 `.tcx.gz` files → 1 note |
| test_only_runs_have_their_files_read | a ride's missing file gives no note |
| test_missing_filename_column_gives_one_note | no Filename column → 1 note, run kept |
| test_read_gps_false_opens_nothing | `read_gps=False` → no GPS, no notes |
| test_file_outside_the_export_folder_is_not_read | `../outside.gpx` → not read, 1 note |
| test_bad_csv_row_is_still_skipped_not_noted | bad date → 1 problem, no GPS note |

### GPS on the command line

| Test | Checks |
| --- | --- |
| test_cli_warns_about_a_damaged_gps_file_but_still_succeeds | `--gps` with a damaged file: warning, exit 0, table uses the CSV distance |
| test_gps_distance_survives_the_local_time_conversion | GPS distance kept after `--timezone` conversion |
| test_files_next_to_the_csv_are_found | file beside activities.csv (no activities/ folder) is found |
| test_cli_does_not_read_gps_files_by_default | without `--gps` a damaged file is never opened: no warning |
| test_gps_flag_turns_reading_on | `--gps` reads the files |
| test_compare_lists_each_run | `--compare`: 1.50 vs 1.38 mi, -7.9%, marked `*` |
| test_compare_says_so_when_no_run_has_gps | no GPS runs → "No runs with GPS data to compare." |
| test_compare_out_saves_all_runs | `--compare-out` writes the comparison CSV columns and values |
| test_compare_only_lists_runs_in_the_shown_periods | `--last 1` lists only runs in that period |
| test_compare_distances_skips_runs_it_cannot_compare | runs with no GPS or no CSV distance are skipped; 2% flag; mean and largest difference |

### Warning settings (test_warnings.py)

| Test | Checks |
| --- | --- |
| test_default_compares_with_last_week_only | 20 → 30 mi: baseline is last week, "more than the week before" |
| test_trailing_average_ignores_bounce_back_after_easy_week | 20, 20, 20, 15, 20: warns with 1 week, not with a 4-week average (18.75) |
| test_trailing_average_still_catches_a_real_ramp | 4 × 20 then 30 with 4 weeks → +50%, message says "average" |
| test_trailing_average_uses_available_weeks_at_the_start | 4 weeks asked, 1 available: 20 → 30 warns, 20 → 21 doesn't |
| test_trailing_average_counts_rest_weeks_as_zero | 10, 0, 15: no warning with 1 week; average 5 with 2 weeks → warns |
| test_baseline_weeks_must_be_positive | `baseline_weeks=0` → MetricsError |
| test_min_previous_miles_ignores_light_weeks | 3 → 4 mi warns, not with a 10-mile minimum; 20 → 30 still warns |
| test_min_previous_miles_boundary_and_trailing_baseline | exactly 10 mi baseline still warns; minimum applies to the average |

### Warning options on the command line

| Test | Checks |
| --- | --- |
| test_cli_options_change_the_warnings | `--baseline-weeks 4`, `--threshold 0.5`, `--min-previous-miles 30` each remove the warning |
| test_cli_rejects_bad_option_values | negative `--threshold` or `--min-previous-miles`, `--baseline-weeks 0` → exit 2 |

### Settings sweep (sweep.py)

| Test | Checks |
| --- | --- |
| test_count_grid_counts_each_combination | warning counts for each threshold, minimum and baseline |
| test_sweep_prints_a_grid_and_marks_the_target | grid shows counts and %, `*` inside the 5–15% target |
| test_sweep_show_lists_the_flagged_weeks | `--show` lists each flagged week with its % |
| test_sweep_checks_its_input | missing folder → exit 1; bad options → usage error |

### Parser (test_parser.py)

| Test | Checks |
| --- | --- |
| test_only_run_type_is_kept | Ride, Yoga and Walk are skipped with no problem |
| test_trail_and_virtual_runs_are_skipped | Trail Run and Virtual Run are not runs |
| test_run_type_ignores_spaces_but_not_case | `Run` with spaces around it counts; `run` and `RUN` don't |
| test_reads_example_row | "Nov 3, 2026, 12:01:22 PM", 3240, 6683.6 → start kept as written (UTC), 6683.6 m, 3240 s, source `csv` |
| test_distance_uses_second_column | meters column is used, not km |
| test_distance_falls_back_to_km | empty meters → km × 1000 |
| test_distance_falls_back_to_km_when_meters_not_a_number | meters `abc` → km × 1000, no problem |
| test_elapsed_time_uses_first_column | 1st Elapsed Time is used, not the 2nd |
| test_thousands_separators_ignored | `1,234` → 1234 |
| test_empty_name_uses_line_number | no name → `line N` in the message |
| test_runs_sorted_oldest_first | runs come back oldest first |
| test_not_a_folder | missing folder → MetricsError |
| test_file_instead_of_folder | a file instead of a folder → MetricsError |
| test_no_activities_csv | no activities.csv → MetricsError |
| test_unreadable_not_utf8 | not UTF-8 → "Could not read activities.csv" |
| test_empty_file | empty file → MetricsError |
| test_missing_required_column | each of the 4 required columns missing → "missing columns: ..." |
| test_no_runs | only rides → "No runs found" |
| test_header_only_has_no_runs | header and no rows → "No runs found" |
| test_bad_date | "Nov 31" skips the row with the full message; other runs kept |
| test_line_numbers_count_the_header | 14th line of the file is reported as line 14 |
| test_missing_or_non_numeric_distance_or_time | empty or non-numeric → "distance or elapsed time is missing." |
| test_negative_nan_infinite | negative, NaN or infinite distance/duration → row skipped |
| test_zero_distance_run_is_kept | 0 m is a valid run with no pace |
| test_blank_lines_ignored | blank lines are skipped with no problem |
| test_short_row_ignored | a row too short to have an Activity Type: no crash, no problem |
| test_bom_header | a file starting with a byte-order mark still loads |
| test_parse_strava_date_single_digit_day_and_pm | " Jan 5, 2026, 1:02:03 PM " → 13:02:03 |
| test_parse_strava_date_rejects_other_formats | "2026-01-05" → MetricsError |
| Test | Checks |
| --- | --- |
| test_help_works | `--help` exits 0 |
| test_csv_has_right_columns_and_values | CSV columns in order; 20 mi week; a ride is ignored; pace 9:00 |
| test_jump_warning_is_printed_and_saved | 20 → 30 mi prints a 50% warning and writes `yes` |
| test_monthly | `--monthly` gives one 50 mi January row |
| test_late_sunday_run_stays_in_sunday_week | with `--timezone America/New_York`, Mon 2 AM UTC (Sun 9 PM) is in Sunday's week |
| test_timezone_utc_keeps_monday | with `--timezone UTC`, the same run starts the next week |
| test_unknown_timezone_exits_2 | `--timezone Mars/Olympus` exits 2 |
| test_plot_makes_a_png | `--plot` creates a PNG |
| test_legend_shows_real_threshold | legend says 10%, 30%, or "25% above 4-week average" |
| test_missing_folder_gives_error | missing folder exits 1 |
| test_no_runs_gives_error | only rides exits 1 |
| test_bad_row_is_skipped | bad row warns; other runs still read |
| test_last_must_be_positive | `--last 0` exits 2 |
| test_year_shows_only_that_year | `--year 2026` shows only 2026; CSV keeps every week |
| test_year_with_no_runs_gives_error | `--year 2019` exits 1 |

### GPX files (test_gps.py)

| Test | Checks |
| --- | --- |
| test_three_point_gpx_distance_and_times | 3 points: 2223.9 m; times read as UTC |
| test_gpx_segments_are_joined_in_order | 2 segments (a pause): the gap is counted as a straight line |
| test_gpx_without_namespace_or_times | plain `<gpx>` with no times still gives 1111.95 m |
| test_gpx_gz_is_read | `.gpx.gz` → same 2223.9 m |
| test_unreadable_time_is_just_none | bad `<time>` → time is None, no error |
| test_empty_gpx_gives_clear_error | empty file → "is empty" |
| test_malformed_gpx_gives_clear_error | cut-off XML → "not valid GPX" |
| test_xml_that_is_not_gpx_gives_clear_error | HTML → "does not look like a GPX" |
| test_gpx_without_points_means_no_gps | no points → NoGpsError (not a problem) |
| test_single_point_has_no_distance | 1 point → NoGpsError, "fewer than 2" |
| test_gpx_bad_coordinates_give_clear_errors | lat `abc` → "no valid lat/lon"; latitude 95 → "Latitude" |
| test_damaged_gz_gives_clear_error | not gzip, or cut off → "could not be unzipped" |
| test_unsupported_file_types | `.tcx`, `.tcx.gz`, no extension → "not supported" |
| test_missing_file | missing file → FileNotFoundError |

### FIT files

Skipped if garmin-fit-sdk is not installed (except the last test).

| Test | Checks |
| --- | --- |
| test_three_point_fit_matches_gpx | same 3 points as FIT → 2223.9 m, degrees and times correct |
| test_fit_gz_is_read | `.fit.gz` → 2223.9 m |
| test_fit_samples_without_a_fix_are_skipped | a sample with no GPS fix is left out |
| test_fit_without_any_gps_means_no_gps | treadmill file → NoGpsError |
| test_bad_fit_files_give_clear_errors | truncated, bit flipped → "damaged"; not FIT → "not a FIT file"; empty → "is empty" |
| test_fit_without_the_library_is_reported_not_crashed | no garmin-fit-sdk → UnsupportedTrackError naming the package |

### GPS distance on a run

| Test | Checks |
| --- | --- |
| test_gps_distance_defaults_to_none_and_converts_to_miles | no GPS → None; 1609.344 m → 1.0 mi; CSV distance untouched |
| test_bad_gps_distance_is_rejected | negative or NaN GPS distance → MetricsError |

### Loading GPS files

| Test | Checks |
| --- | --- |
| test_csv_distance_is_kept_and_gps_distance_is_added | CSV distance kept, GPS distance added, no notes |
| test_fit_gz_file_is_used_by_the_loader | `.fit.gz` listed in Filename is read |
| test_run_without_a_filename_is_not_an_error | empty Filename → no GPS, no note |
| test_file_with_no_gps_is_not_an_error | GPX with no points → no GPS, no note |
| test_indoor_fit_is_not_an_error | indoor FIT → no GPS, no note |
| test_missing_files_are_reported_once_and_runs_are_kept | 3 missing files → 3 runs kept, 1 note |
| test_damaged_file_keeps_the_run_with_its_csv_distance | damaged GPX → run kept with CSV distance, 1 note naming it |
| test_unsupported_types_are_reported_once_per_kind | 2 `.tcx.gz` files → 1 note |
| test_only_runs_have_their_files_read | a ride's missing file gives no note |
| test_missing_filename_column_gives_one_note | no Filename column → 1 note, run kept |
| test_read_gps_false_opens_nothing | `read_gps=False` → no GPS, no notes |
| test_file_outside_the_export_folder_is_not_read | `../outside.gpx` → not read, 1 note |
| test_bad_csv_row_is_still_skipped_not_noted | bad date → 1 problem, no GPS note |

### GPS on the command line

| Test | Checks |
| --- | --- |
| test_cli_warns_about_a_damaged_gps_file_but_still_succeeds | `--gps` with a damaged file: warning, exit 0, table uses the CSV distance |
| test_gps_distance_survives_the_local_time_conversion | GPS distance kept after `--timezone` conversion |
| test_files_next_to_the_csv_are_found | file beside activities.csv (no activities/ folder) is found |
| test_cli_does_not_read_gps_files_by_default | without `--gps` a damaged file is never opened: no warning |
| test_gps_flag_turns_reading_on | `--gps` reads the files |
| test_compare_lists_each_run | `--compare`: 1.50 vs 1.38 mi, -7.9%, marked `*` |
| test_compare_says_so_when_no_run_has_gps | no GPS runs → "No runs with GPS data to compare." |
| test_compare_out_saves_all_runs | `--compare-out` writes the comparison CSV columns and values |
| test_compare_only_lists_runs_in_the_shown_periods | `--last 1` lists only runs in that period |
| test_compare_distances_skips_runs_it_cannot_compare | runs with no GPS or no CSV distance are skipped; 2% flag; mean and largest difference |

### Warning settings (test_warnings.py)

| Test | Checks |
| --- | --- |
| test_default_compares_with_last_week_only | 20 → 30 mi: baseline is last week, "more than the week before" |
| test_trailing_average_ignores_bounce_back_after_easy_week | 20, 20, 20, 15, 20: warns with 1 week, not with a 4-week average (18.75) |
| test_trailing_average_still_catches_a_real_ramp | 4 × 20 then 30 with 4 weeks → +50%, message says "average" |
| test_trailing_average_uses_available_weeks_at_the_start | 4 weeks asked, 1 available: 20 → 30 warns, 20 → 21 doesn't |
| test_trailing_average_counts_rest_weeks_as_zero | 10, 0, 15: no warning with 1 week; average 5 with 2 weeks → warns |
| test_baseline_weeks_must_be_positive | `baseline_weeks=0` → MetricsError |
| test_min_previous_miles_ignores_light_weeks | 3 → 4 mi warns, not with a 10-mile minimum; 20 → 30 still warns |
| test_min_previous_miles_boundary_and_trailing_baseline | exactly 10 mi baseline still warns; minimum applies to the average |

### Warning options on the command line

| Test | Checks |
| --- | --- |
| test_cli_options_change_the_warnings | `--baseline-weeks 4`, `--threshold 0.5`, `--min-previous-miles 30` each remove the warning |
| test_cli_rejects_bad_option_values | negative `--threshold` or `--min-previous-miles`, `--baseline-weeks 0` → exit 2 |

### Settings sweep (sweep.py)

| Test | Checks |
| --- | --- |
| test_count_grid_counts_each_combination | warning counts for each threshold, minimum and baseline |
| test_sweep_prints_a_grid_and_marks_the_target | grid shows counts and %, `*` inside the 5–15% target |
| test_sweep_show_lists_the_flagged_weeks | `--show` lists each flagged week with its % |
| test_sweep_checks_its_input | missing folder → exit 1; bad options → usage error |

### Parser (test_parser.py)

| Test | Checks |
| --- | --- |
| test_only_run_type_is_kept | Ride, Yoga and Walk are skipped with no problem |
| test_trail_and_virtual_runs_are_skipped | Trail Run and Virtual Run are not runs |
| test_run_type_ignores_spaces_but_not_case | `Run` with spaces around it counts; `run` and `RUN` don't |
| test_reads_example_row | "Nov 3, 2026, 12:01:22 PM", 3240, 6683.6 → start kept as written (UTC), 6683.6 m, 3240 s, source `csv` |
| test_distance_uses_second_column | meters column is used, not km |
| test_distance_falls_back_to_km | empty meters → km × 1000 |
| test_distance_falls_back_to_km_when_meters_not_a_number | meters `abc` → km × 1000, no problem |
| test_elapsed_time_uses_first_column | 1st Elapsed Time is used, not the 2nd |
| test_thousands_separators_ignored | `1,234` → 1234 |
| test_empty_name_uses_line_number | no name → `line N` in the message |
| test_runs_sorted_oldest_first | runs come back oldest first |
| test_not_a_folder | missing folder → MetricsError |
| test_file_instead_of_folder | a file instead of a folder → MetricsError |
| test_no_activities_csv | no activities.csv → MetricsError |
| test_unreadable_not_utf8 | not UTF-8 → "Could not read activities.csv" |
| test_empty_file | empty file → MetricsError |
| test_missing_required_column | each of the 4 required columns missing → "missing columns: ..." |
| test_no_runs | only rides → "No runs found" |
| test_header_only_has_no_runs | header and no rows → "No runs found" |
| test_bad_date | "Nov 31" skips the row with the full message; other runs kept |
| test_line_numbers_count_the_header | 14th line of the file is reported as line 14 |
| test_missing_or_non_numeric_distance_or_time | empty or non-numeric → "distance or elapsed time is missing." |
| test_negative_nan_infinite | negative, NaN or infinite distance/duration → row skipped |
| test_zero_distance_run_is_kept | 0 m is a valid run with no pace |
| test_blank_lines_ignored | blank lines are skipped with no problem |
| test_short_row_ignored | a row too short to have an Activity Type: no crash, no problem |
| test_bom_header | a file starting with a byte-order mark still loads |
| test_parse_strava_date_single_digit_day_and_pm | " Jan 5, 2026, 1:02:03 PM " → 13:02:03 |
| test_parse_strava_date_rejects_other_formats | "2026-01-05" → MetricsError |
