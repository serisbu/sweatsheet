# sweatsheet — REPORT

**Group:** Phat Duong, Selman Eris, Emily Xu, Alex Bernhardt

**User:** Emily Michelsen, a runner who records her runs on Strava

**Demo Video:** https://drive.google.com/file/d/1jSoNsjVMMv8EhsZ6CESDuII7FmZUtmMF/view?usp=drive_link

## 1. Deliverable & what is left undone
**What we made:**

Sweatsheet, a command line program that parses a Strava export and turns it into weekly or monthly mileage, a pace trend, and a warning when weekly mileage jumps too fast. It prints a summary table and can save a CSV and a PNG chart.

- **Reading:** `parser.py` reads `activities.csv` and keeps only the "runs". `gps.py` reads the GPX and FIT files, including gzipped ones, and stores the distance along each GPS track beside the CSV distance.
- **Analysis:** `metrics.py` computes haversine distance, pace, weekly and monthly totals, the pace trend and the mileage-jump warning. The shared dataclasses are in `models.py`.
- **Output:** `cli.py` covers every option, the summary table, CSV export, error messages and exit codes. `plot.py` draws a black-and-white bar chart, and its legend states the warning rule in use. `compare.py` lists the CSV and GPS distance for each run.
- **Tuning:** `sweep.py` counts how many weeks get warnings under each setting. We chose the defaults from its output (Section 2.1).
- **Tests and packaging:** 140 pytest tests cover metrics, GPS reading, warnings, the parser and the CLI. The project installs with pip or uv. On the `release` branch, a GitHub Actions workflow builds standalone executables for Linux, macOS and Windows, so users don't need Python installed.

**Left undone:**
- **Time zones for travel.** Times are converted to one time zone (this computer's, or `--timezone`), so runs recorded while traveling may land on the wrong day. Each FIT file stores its own local time, but only 672 of 840 runs have a FIT file.
- **Which distance is right.** We have not decided whether the CSV or GPS distance is more accurate. Totals and warnings use the CSV distance, and `--compare` gives the numbers needed to decide.
- **Unsupported input.** `.tcx` files are not read. Only the activity type `Run` is counted, so Trail Run and Virtual Run are skipped.
- **Averaging and rest weeks.** We think rest weeks make averaged baselines flag more weeks (Section 2.1), but we have not confirmed it.

**Future work:**
- **More activity types.** Strava also records rides, swims, walks and workouts. The parser already reads every activity's type and filters with `RUN_TYPES`, so rides and walks could get their own totals and warnings. Weight training is harder, because Strava stores only its time and heart rate, not sets, reps or weight.
- **Per-run local time.** Use the local time stored in each FIT file, so runs recorded while traveling land on the right day.

## 2. Design decisions

### 2.1 When to warn about a mileage jump

Our first rule was the common "10% rule": warn when a week is more than 10% above the week before. On Emily's 246 weeks it flagged 95 (39%). Most of these were ordinary weeks after a light or rest week, so the warning stopped meaning anything. We wanted it on roughly 5–15% of weeks.

There were three settings to choose: the **threshold** (10–30%), a **minimum baseline** below which no warning is given (0–15 miles), and the **baseline** itself (last week, or the average of the previous 2–4 weeks). `sweep.py` counted the flagged weeks for all 80 combinations:

| Baseline | Min. baseline | 10% | 20% | 30% |
| --- | --- | --- | --- | --- |
| Last week | 0 mi | 95 (39%) | 82 (33%) | 58 (24%) |
| Last week | 10 mi | 64 (26%) | 53 (22%) | **34 (14%)** |
| Last week | 15 mi | 43 (17%) | 35 (14%) | 20 (8%) |
| Avg. of 3 weeks | 0 mi | 107 (43%) | 82 (33%) | 63 (26%) |
| Avg. of 3 weeks | 15 mi | 63 (26%) | 40 (16%) | 25 (10%) |

- **The threshold alone is not enough.** With no minimum, even 30% flags 24–27% of weeks for every baseline.
- **The minimum baseline matters most.** Many flagged weeks were small increases after a light week.
- **Averaging did not help.** With no minimum, the averaged baselines flagged as many weeks as last week alone or more (105–107 against 95 at 10%). A likely reason is that rest weeks count as zero and pull the average down, so the next normal week looks like a jump.

**Choice:** warn when a week is more than 30% above the previous week and that week was at least 10 miles. This flags 34 weeks (14%) and still catches real jumps, such as 21.8 to 34.6 miles. A 15-mile minimum would flag fewer weeks, but it would never warn a runner whose weeks are under 15 miles. All three settings stay available as options (`--threshold`, `--min-previous-miles`, `--baseline-weeks`).

### 2.2 What to do with bad input

`parser.py` - A real Strava export has hundreds of activities, and some entries might have problems. We decided to handle problems in three levels:

1. **A problem with the whole file stops the program** with one error line and exit code 1. This covers a missing folder or `activities.csv`, a file that can't be read or is empty, missing required columns, or no runs at all. A useful summary is impossible in these cases.
2. **A bad row is skipped with a warning.** This covers an invalid date, or a distance that is missing or negative. The program prints a warning with the line number and run name, for example `activities.csv line 14 ('Morning Run'): Could not read the date 'Nov 31, 2026'`. All the other runs are still used.
3. **A bad GPS file never drops a run.** The run keeps its CSV distance and a note is printed. Problems that would repeat for every file, such as missing files or an unsupported format, are reported once in total. Indoor runs with no GPS points produce no note.

To make this possible, `load_export()` returns a `LoadResult` with three lists (`runs`, `problems`, `notes`) and prints nothing itself. The CLI decides how to show each list, and the tests check the messages directly. Values are checked in one place: `RunRecord`, which rejects negative, NaN, and infinite numbers.

The parser also handles certain quirks in `activities.csv`:
- Strava repeats the "Distance" column (once in km, once in metres), so columns are looked up by name and position.
- Short rows return empty values rather than crashing.
- The file is opened as `utf-8-sig` to strip the byte-order mark at its start.
- Reading the GPS files is opt-in (`--gps`), because decoding ~840 FIT files can take long (~52 seconds).
- GPS file paths that point outside the export folder are refused.

## 3. AI log

| Member | Tool | Used for | What we checked or rejected |
| --- | --- | --- | --- |
| Emily | Claude | Comparing project ideas against the handout's grading criteria; first look at the real export | We checked the ideas against the handout ourselves. Claude found that most runs are FIT files rather than GPX, and that Strava stores times in UTC. Both shaped the design. |
|  |  | Tightening SPEC.md after the first draft | We checked it against the code and the project requirements. |
| Selman | Claude | Drafting `metrics.py`, `models.py`, their tests and the first full SPEC.md | We questioned design choices (frozen dataclasses, `@property`, validation in `__post_init__`) before using them, ran the tests, and compared the spec with the code. |
|  |  | `gps.py`, `gps_distance_m`, `--gps`, `--compare` | We limited the scope to GPX/FIT reading and kept the CSV distance as the main distance. A hand-built FIT file exposed a bug: the SDK returns no data if `check_integrity()` is called first on the same decoder. A test now covers it. We timed a full read (about 52 s), which is why `--gps` is opt-in. We reviewed the SDK's license and known vulnerabilities. |
|  |  | `baseline_weeks` and `sweep.py` | We tried it on made-up data, then on the real export. Averaging did not reduce warnings as we expected, so it stayed an option, not the default. |
| Alex | Claude | Drafting `parser.py` and `test_parser.py` | We checked the column handling against the real export, where "Distance" and "Elapsed Time" each appear twice, and ran the tests. We kept printing out of the parser so the CLI and tests decide how to show problems, and we left checking values to `RunRecord`. Comparing SPEC with the code found two mismatches (the km fallback also applies when the metres value isn't a number; "folder not found" is checked by the CLI), so we fixed SPEC and added a test. |
|  |  | Tightening REPORT.md from each member's notes | We checked each member's claims against the code and repository |
| Phat | Claude + Gemini | Drafting README.md and make sure that all documentations are consistent with each other and with the code | We checked to make sure that the values in SPEC.md, README.md, CLI --help, and code comments are exactly the same. |

### One place the AI was wrong

The first time we ran sweatsheet with GPS reading on Emily's export, it printed "815 activity file(s) listed in activities.csv were not found". Claude guessed that the export had been unzipped, turning the `.fit.gz` files into plain `.fit`, and suggested a fix that changed the file extension. Running `ls` showed the guess was wrong. The folder held 1,284 `.fit.gz` files and only 19 `.fit` files, which matched the CSV. The real cause was the folder layout. The export folder was itself named `activities`, with `activities.csv` next to the files, so the `activities/` subfolder the loader looked in didn't exist. The fix was to also look for the bare file name next to the CSV, with a test, not to change extensions. The wrong guess also made our first timing meaningless, because only about 25 files had actually been read. We learned to treat the AI's diagnosis as a hypothesis and to let evidence from the real files settle it.

## 4. What each member did

**Phat Duong — packaging and automation.**
- Packaging: Wrote the README and reviewed SPEC.md. Set up Ruff for formatting and linting (pycodestyle, Pyflakes, isort and flake8-bugbear rules). Packaged sweatsheet as a single-file PyInstaller executable (`build.sh`).
- Release Automation: Wrote the GitHub Actions release workflow (on the `release` branch), which runs the tests on Linux, macOS and Windows when code is merged to the `release` branch. It then builds and smoke-tests an executable for each system and publishes them as a GitHub Release, refusing any version number that is already released.

**Selman Eris — analytics and GPS**
- Analytics: Wrote `metrics.py` (haversine distance, pace, weekly and monthly summaries, pace trend, the jump warning) and moved the shared dataclasses into `models.py`.
- GPS: Wrote `gps.py` (GPX/FIT reading) and `compare.py` (`--compare`, `--compare-out`). Added the `baseline_weeks` option and `sweep.py`, whose output set the warning defaults. Wrote the tests for metrics, GPS reading and warnings.

**Emily Xu — command line, charts, and user contact.**
- Command line & Charts: Wrote `cli.py` (all options, the summary table, CSV export, error messages, exit codes) and `plot.py`. Added `--year`, `--last` and `--timezone`, made the chart legend show the actual warning rule, and set the `--min-previous-miles` default to 10. Wrote `test_cli.py`.
- Spec: Started SPEC.md, wrote Section 5 and its tests, updated Sections 2–4, and rewrote the spec to be more concise.
- User Contact: Worked with our user, collected her Strava export, and kept the real data out of the repository.

**Alex Bernhardt — parsing and documentation.**
- Parsing: Wrote `parser.py` (reading `activities.csv` with the three error levels) and `test_parser.py` (29 tests).
- Documentation: Wrote `pyproject.toml`, brought SPEC sections 2 and 6 in line with Parser, wrote the REPORT, and recorded & edited the presentation video.
