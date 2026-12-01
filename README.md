# Sweatsheet

Running summaries from your own Strava export.

Point `sweatsheet` at the unzipped export folder and it gives you weekly or monthly mileage, run counts, longest run, average pace, a pace trend, and a friendly warning when your weekly mileage jumps too fast. You can save the results as a CSV and a bar chart (PNG). Everything runs locally on your own files. There is no Strava login, API key, or subscription.

## Features

- **Weekly or monthly totals**: total miles, number of runs, longest run, and average pace per period.
- **Pace trend**: tells you whether you are getting faster, getting slower, or holding steady.
- **Mileage-jump warning**: flags any week more than 30% above the week before. The threshold, a minimum baseline, and a multi-week baseline are all adjustable (see [Usage](#usage)).
- **GPS check**: optionally compares each run's `activities.csv` distance with the distance measured from its GPX/FIT file.
- **CSV and chart export**: a full CSV of every period and a black-and-white-friendly bar chart.
- **Forgiving input**: a bad row in `activities.csv` is skipped with a warning instead of crashing the run.

## Install & Build
### Direct Installation (***User Recommended***)
- Go to [the latest release](https://github.com/serisbu/sweatsheet/releases/latest)
- Download the right version based on your OS
- Go to your download folder and run it directly from your console:

    - Windows
        ```cmd
        sweatsheet-windows-x86_64.exe --help
        ```

    - Linux 
        ```bash
        sweatsheet-linux-x86_64 --help
        ```

    - MacOS
        ```bash
        sweatsheet-macos-arm64 --help
        ```

### Install with `uv` (Developer Recommended)
- Install [uv](https://docs.astral.sh/uv/getting-started/installation/)

- Install package:
    ```bash
        git clone <this repo>
        cd sweatsheet
    ```
#### Direct Build:
```bash
uv tool install .
```

To upgrade after pulling new changes, run `uv tool install --reinstall .`. To remove it, run `uv tool uninstall sweatsheet`.

#### Build with virtual environment:
```bash
uv sync
source ./.venv/bin/activate
```



Prefer not to build anything? From the cloned folder, run it directly with `uv run sweatsheet FOLDER ...`. uv creates a local `.venv` on first use.

## Get your data

1. Request your archive from Strava (Settings → My Account → Download or Delete Your Account → Request Your Archive).
2. Unzip the file Strava emails you.
3. Use the unzipped folder as `FOLDER` below. `activities.csv` must sit directly inside it, not in a subfolder.

## Usage

```
sweatsheet FOLDER [--monthly] [--out FILE.csv] [--plot FILE.png] [--last N] [--year YYYY]
                  [--timezone ZONE] [--threshold X] [--min-previous-miles M] [--baseline-weeks N]
                  [--gps] [--compare] [--compare-out FILE.csv]
```

| Option | Meaning | Default |
| --- | --- | --- |
| `FOLDER` | Unzipped Strava export folder containing `activities.csv` | required |
| `--monthly` | Group by calendar month instead of week | weekly |
| `--out FILE.csv` | Save every period as a CSV | not saved |
| `--plot FILE.png` | Save a bar chart of miles per period | not saved |
| `--last N` | Number of recent periods to print and chart | 12 |
| `--year YYYY` | Print and chart one year instead of the recent periods | off |
| `--timezone ZONE` | Time zone used to decide which day and week a run falls in, e.g. `America/Los_Angeles` | this computer's time zone |
| `--threshold X` | Warn when a week is more than this fraction above its baseline (`0.30` = 30%) | `0.30` |
| `--min-previous-miles M` | Don't warn when the baseline is below `M` miles, which ignores jumps from very light weeks (default `10`, `0` = off) | `10` |
| `--baseline-weeks N` | Compare each week with the average of the previous `N` weeks instead of just last week | `1` |
| `--gps` | Also read the GPX/FIT files and measure distance from GPS points (see [GPS files](#gps-files)) | off |
| `--compare` | Print each shown run's `activities.csv` distance next to its GPS distance (turns on `--gps`) | off |
| `--compare-out FILE.csv` | Save the CSV-vs-GPS comparison for all runs (turns on `--gps`) | not saved |

The warning options only matter for weekly summaries; `--monthly` never shows warnings.

### Examples

```bash
# Last 12 weeks, printed to the screen
sweatsheet ~/Downloads/strava-export

# Everything in 2026, saved as a CSV and a chart
sweatsheet ~/Downloads/strava-export --year 2026 --out 2026.csv --plot 2026.png

# Monthly view
sweatsheet ~/Downloads/strava-export --monthly --last 24

# Runner on the West Coast
sweatsheet ~/Downloads/strava-export --timezone America/Los_Angeles

# Fewer false alarms: ignore light weeks, compare with the average of the last 4 weeks
sweatsheet ~/Downloads/strava-export --min-previous-miles 10 --baseline-weeks 4

# Check how close the CSV distances are to the GPS distances
sweatsheet ~/Downloads/strava-export --compare --compare-out distances.csv
```

### Sample output

```
Read 7 runs.

Start        Miles  Runs  Longest   Pace
2026-10-05     6.2     2      3.1  13:41
2026-10-12     9.9     1      9.9   9:03  !
2026-10-19     9.9     2      5.0   9:03
2026-10-26    14.9     1     14.9   8:03  !
2026-11-02     5.0     1      5.0   9:03

Pace trend: getting faster

Heads up! Week of Oct 12: 9.9 mi is 60% more than the week before (6.2 mi). Big jumps in weekly mileage can raise injury risk, so consider building up more gradually.

Heads up! Week of Oct 26: 14.9 mi is 50% more than the week before (9.9 mi). Big jumps in weekly mileage can raise injury risk, so consider building up more gradually.
```

A `!` marks a week whose mileage jumped. Warnings are weekly only; `--monthly` does not show them.

## Output files

**CSV** (`--out`) has one row per period, oldest first, with these columns:

`period_start, total_miles, run_count, longest_run_miles, avg_pace, warning`

The CSV always contains every period, even when `--last` or `--year` limits what is printed. `warning` is `yes` or empty.

**Chart** (`--plot`) has one bar per period. Gray bars are normal weeks; white striped bars are mileage jumps. The legend states the rule used, for example "Mileage jump (more than 30%)". Gray and stripes (rather than color) keep it readable when printed in black and white.

**Comparison CSV** (`--compare-out`) has one row per run that has GPS data:

`date, name, csv_miles, gps_miles, diff_miles, diff_percent`

The difference is GPS minus CSV, so a positive number means the GPS distance is longer. With `--compare`, the same comparison for the periods shown is printed to the screen, with a `*` where the two differ by more than 2%, followed by averages for all compared runs.

## How the numbers are worked out

- **Weeks** run Monday to Sunday. **Months** are calendar months. Weeks or months with no runs between your first and last run show as zero-mile rows.
- **Run times** are converted from Strava's UTC to your computer's time zone (or `--timezone`) before runs are grouped, so a Sunday-evening run lands in Sunday's week (see [Limitations](#limitations)).
- **Pace** is elapsed time divided by distance, in minutes:seconds per mile. A period's pace is distance-weighted (total time ÷ total miles), not an average of individual paces: 1 mi at 8:00 plus 3 mi at 10:00 is 9:30.
- **Elapsed time includes pauses**, since that is what Strava's CSV records.
- **Pace trend** is a least-squares line through the period paces. A slope below −2 s/mi per period is "getting faster", above +2 is "getting slower", otherwise "holding steady".
- **Mileage jump** means more than +30% (`--threshold`) over the baseline, which is last week's miles, or the average of the previous `--baseline-weeks` weeks (rest weeks count as 0). Exactly at the threshold does not warn, a decrease never warns, and a week with a zero-mile baseline does not warn. With `--min-previous-miles`, a baseline below that many miles does not warn either.

## What counts as a run

Only activities whose **Activity Type is exactly `Run`** are counted. Rides, walks, yoga, and also Trail Run and Virtual Run are skipped silently.

## GPS files

Strava exports a GPX or FIT file for most activities. With `--gps`, sweatsheet opens the file named in each run's `Filename` column and measures distance along the GPS points with the haversine formula. Supported: `.gpx`, `.gpx.gz`, `.fit`, `.fit.gz`.

This is off by default, and slow (about a minute for ~800 runs). The GPS distance is stored next to the CSV distance so the two can be compared with `--compare` or `--compare-out` (which turn `--gps` on for you), but **all totals still use the distance from `activities.csv`**. A damaged, missing or unsupported GPS file never removes a run; you get a warning and the run keeps its CSV distance. Indoor runs with no GPS positions are not treated as a problem.

## Errors and warnings

Problems are printed to stderr as a single line with no traceback.

| Situation | Result | Exit code |
| --- | --- | --- |
| Success | Summary printed | 0 |
| A bad row in `activities.csv` (unreadable date, missing or negative distance or time) | `warning: skipped ...`, other rows still used | 0 |
| A problem with a GPS file (only with `--gps`) | `warning: ...`, run kept with its CSV distance | 0 |
| Folder missing, no `activities.csv`, unreadable or empty file, missing columns, or no runs | `error: ...` | 1 |
| `--year` with no runs in that year | `error: no runs in YYYY` | 1 |
| Bad option (for example `--last 0`, a negative `--threshold`, or `--baseline-weeks 0`) | Usage message | 2 |
| Unknown `--timezone` | `error: unknown time zone: ...` | 2 |

## Project layout

```
src/sweatsheet/
  cli.py       command line, table and CSV output, local-time conversion
  parser.py    reads activities.csv (and GPS files) into RunRecords
  gps.py       reads GPX/FIT tracks and measures GPS distance
  metrics.py   distance, pace, weekly/monthly summaries, trend, jump warnings
  compare.py   compares CSV distance with GPS distance (--compare)
  plot.py      mileage bar chart
  models.py    shared data shapes (RunRecord, PeriodSummary, JumpWarning, ...)
  sweep.py     helper that counts how many warnings each warning setting would give
tests/         pytest suite for the CLI, parser, GPS reading, metrics and warnings
SPEC.md        detailed specification
```

Distances are stored in meters and durations in seconds throughout; miles and pace are derived.

## Development

```bash
uv sync          # creates .venv and installs the project plus the dev group (pytest, ruff)
uv run pytest
uv run ruff check
```

The `build` group (PyInstaller) is not installed by default; add it with `uv sync --group build`.

The FIT-file tests are skipped automatically if `garmin-fit-sdk` is not installed.

## Limitations

- **One time zone for all runs**: your computer's, or the one given with `--timezone`. Runs recorded elsewhere (for example while traveling) may land on a different day or week.
- Only activities of type `Run` are counted.
- `.tcx` files are not supported.
- GPS distance is not yet used in any totals.
- Strava's date format (for example `Nov 3, 2026, 12:01:22 PM`) is expected, which is how an English-language export writes it.