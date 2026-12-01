# sweatsheet — SPEC

## 1\. Overview

**User**: Emily Michelsen, a runner who records her runs on Strava.\
\
**Need**: Emily wants to see her weekly and monthly mileage, her pace trend over time, and a warning when her weekly mileage jumps too fast, all from her own Strava export, in a CSV and chart she can keep, without copying numbers by hand or paying for a subscription.
### Program functions:
**Read & Parse**: Read folders containing raw GPX and CSV (activities.csv) running files, gracefully handling any broken or corrupted files without crashing.\
\
**Compute Metrics & Analyze**: Calculate the running distance from GPS tracking points, along with total time and average pace per mile. Group all the runs into weekly and monthly totals (total miles, number of runs, and longest run), track pace trends over time, and trigger a friendly warning if a runner's weekly mileage jumps too quickly to prevent injury.\
\
**Export & Output**: Output clean CSV summary reports and automatically generate simple PNG charts showing weekly mileage progress via a command-line interface


## 2\. Input
 
All reading is done in parser.py. The command line calls one function, load\_export(folder), which returns the runs (oldest first) and a list of problems.
 
### Folder layout
 
sweatsheet takes one folder: the unzipped Strava export. It must contain activities.csv directly inside it, not in a subfolder.
 
| Path | Status |
| ----- | ----- |
| activities.csv | Required. All runs are read from this file. |
| activities/ (the GPX, FIT and .gz files Strava includes) | Not read yet. |
 
### File types
 
| Type | Status |
| ----- | ----- |
| activities.csv | Supported |
| GPX | Not supported yet. The distance and pace math for GPS points exists in metrics.py (run\_from\_track), but there is no GPX file reader. |
| FIT | Not supported yet |
| .gz (compressed files) | Not supported yet |
 
### Which activities count as runs
 
A row counts as a run when its Activity Type is exactly Run (spaces around it are ignored; capital letters matter). Everything else is skipped without a message: rides, walks, yoga, and also Trail Run and Virtual Run. The accepted types are listed in RUN\_TYPES in parser.py.
 
### Columns used from activities.csv
 
| Column | Used for |
| ----- | ----- |
| Activity Date | start of the run. Read as written in the file (Strava writes UTC), e.g. "Nov 3, 2026, 12:01:22 PM". The parser does not convert time zones; the command line does (see Section 5). |
| Activity Type | run or not (see above) |
| Activity Name | the run's name in messages; if empty, "line N" is used instead |
| Distance (second column) | distance in meters |
| Distance (first column) | used only if the second is empty: kilometers × 1000 |
| Elapsed Time (first column) | duration in seconds. This includes paused time. |
 
Strava repeats the Distance and Elapsed Time headers, so the parser tells the columns apart by position. Thousands separators in numbers (1,234) are ignored.
 
### Bad, empty, or missing files
 
**A problem with the whole input stops the program.** It prints one line, error: followed by the message, to stderr, with no traceback, and exits with code 1.
 
| Situation | Message |
| ----- | ----- |
| folder does not exist or is not a folder | folder not found: ... |
| no activities.csv in the folder | No activities.csv found in ... Point sweatsheet at the unzipped Strava export folder. |
| activities.csv cannot be read (no permission, not UTF-8 text) | Could not read activities.csv: ... |
| activities.csv is empty | activities.csv is empty. |
| a required column is missing (Activity Date, Activity Type, Elapsed Time, Distance) | activities.csv does not look like a Strava export (missing columns: ...). |
| the file has no runs | No runs found in ... Only activities with Activity Type Run are counted. |
 
**A problem with one row does not stop the program.** That row is skipped, one warning is printed to stderr, and the other rows are still used. The exit code stays 0. The warning looks like this, where the line number counts rows in the file and the header is line 1:
 
warning: skipped activities.csv line 14 ('Morning Run'): Could not read the date 'Nov 31, 2026, 12:01:22 PM'.
 
| Situation | Message ends with |
| ----- | ----- |
| the date is not in Strava's format | Could not read the date '...'. |
| distance or elapsed time is empty or not a number | distance or elapsed time is missing. |
| distance or elapsed time is negative, NaN or infinite | Run '...': distance cannot be negative. (or "is not a valid number", or the same for duration) |
 
**Ignored without any message:** blank lines, activities that are not runs, and rows too short to contain an Activity Type.

## 3\. Data model

All shared data shapes live in models.py. Distances are stored in **meters** and durations in **seconds**; miles and pace are derived.

### TrackPoint

One GPS sample from a GPX file.

| Field | Type | Notes |
| :---- | :---- | :---- |
| lat | float | degrees, must be in \-90..90 |
| lon | float | degrees, must be in \-180..180 |
| time | datetime or None | timestamp of the sample |

 

### RunRecord

One run, in the single shape that both the GPX and CSV parsers produce. Immutable (frozen=True) and validated when created.

| Field | Type | Notes |
| :---- | :---- | :---- |
| start | datetime | when the run began |
| distance\_m | float | total distance in meters, \>= 0 |
| duration\_s | float | total elapsed time in seconds, \>= 0 |
| source | str | where it came from, e.g. "gpx", "csv" (default "unknown") |
| name | str | optional label, e.g. file name or activity title |
~
 

Derived properties:

| Property | Meaning |
| :---- | :---- |
| run\_date | the date part of start |
| distance\_miles | distance\_m / 1609.344 |
| pace\_s\_per\_mile | duration\_s / distance\_miles in seconds per mile, or None if distance is 0 |

 

Validation (raises MetricsError): start must be a datetime; distance and duration must be finite numbers (not NaN or infinity) and not negative.

### PeriodSummary

One row of the weekly or monthly summary (the same class is used for both).

| Field | Type | Notes |
| :---- | :---- | :---- |
| period\_start | date | the Monday (weekly) or the 1st of the month (monthly) |
| total\_miles | float | sum of run distances in the period |
| run\_count | int | number of runs in the period |
| longest\_run\_miles | float | longest single run, 0.0 if no runs |
| avg\_pace\_s\_per\_mile | float or None | distance-weighted pace; None if no miles in the period |

 

avg\_pace property: the same pace formatted as m:ss, or \-- if there is none.

### JumpWarning

One weekly-mileage warning.

| Field | Type | Notes |
| :---- | :---- | :---- |
| week\_start | date | Monday of the week that jumped |
| previous\_miles | float | miles in the week before |
| current\_miles | float | miles in this week |
| pct\_increase | float | 0.5 means \+50% |
| message | str | friendly text for the user |

 

### MetricsError

A ValueError subclass raised for bad input. Its message is written to be shown to the user as-is. 

## 4\. Calculations

All calculations are in metrics.py.

### Distance

•       Haversine (great-circle) distance between consecutive trackpoints, summed in file order.

•       Earth radius: **6,371,008.8 m** (mean radius). Meters per mile: **1609.344**.

•       No smoothing or filtering of GPS noise is applied.

### Duration

•       Elapsed seconds from the first trackpoint's timestamp to the last one's. Paused time is included.

### Pace

•       Pace \= duration / distance, in seconds per mile.

•       Shown as m:ss per mile, rounded to the nearest second (e.g. 487.0 s becomes 8:07). No pace is shown as \--.

•       A run with zero distance has no pace (None).

•       The pace of a week or month is **distance-weighted**: total time of the runs that covered distance divided by their total miles. It is not the average of the individual run paces. Example: 1 mi at 8:00 plus 3 mi at 10:00 gives 9:30, not 9:00.

### Week and month

•       A week runs Monday to Sunday (ISO weeks). A month is a calendar month.

•       A run belongs to the period containing the date of its start, exactly as given. metrics.py does not convert time zones: the command line first moves each start from UTC to the local time zone (this computer's, or \--timezone). See Section 5.

•       Periods with no runs between the first and last run are included as zero-mile rows (fill\_gaps=True, the default). They can be left out with fill\_gaps=False.

•       Empty input gives an empty summary.

### Pace trend

•       The slope is a least-squares line through the pace of each period, in seconds per mile per period. Negative means getting faster, positive means getting slower. Periods without a pace are skipped; fewer than 2 periods with a pace gives no slope.

•       Label: slope below \-2 s/mi per period is "getting faster", above \+2 is "getting slower", otherwise "holding steady". With no slope: "not enough data to see a pace trend yet".

•       Rolling pace: the mean pace over the last N periods that had a pace (default N \= 4), aligned with the summary rows.

### Weekly mileage warning

•       A week triggers a warning when its miles are **more than 30%** above its baseline (WEEKLY\_JUMP\_THRESHOLD \= 0.30). Exactly \+30% does not warn.

•       The baseline is last week's miles. With baseline\_weeks \= N (\--baseline-weeks), it is the average of the previous N weeks; rest weeks count as 0 miles.

•       20 to 30 miles (+50%) warns. 20 to 25 miles (+25%) does not. A decrease never warns.

•       If the baseline is 0 miles there is nothing to compare to, so there is no warning.

•       min\_previous\_miles: no warning when the baseline is below 10 miles (default 10, \--min-previous-miles). This ignores jumps from very light weeks, e.g. 5 to 8 miles (+60%).

•       Why these defaults: on Emily's 246 weeks, the earlier rule (more than 10% above last week, no minimum) flagged 95 weeks (39%). More than 30% with a 10-mile minimum flags 34 weeks (14%) and still catches real jumps such as 21.8 to 34.6 miles. The settings are compared in sweep.py.

•       Message format: Heads up\! Week of Jan 12: 30.0 mi is 50% more than the week before (20.0 mi). Big jumps in weekly mileage can raise injury risk, so consider building up more gradually.

### Invalid input

Each of these raises MetricsError with a readable message instead of crashing:

| Situation | Message starts with |
| :---- | :---- |
| fewer than 2 trackpoints (including an empty track) | Need at least 2 GPS trackpoints |
| trackpoint without a timestamp | GPS trackpoints are missing timestamps. |
| timestamps mix timezone-aware and naive times | GPS timestamps mix timezone-aware and naive times. |
| timestamps do not increase | GPS timestamps do not move forward in time. |
| latitude outside \-90..90 | Latitude ... is out of range |
| longitude outside \-180..180 | Longitude ... is out of range |
| pace asked for a zero-distance run | Pace is undefined for a run with zero distance. |
| negative, NaN or infinite distance or duration | Run '\<name\>': distance ... or duration ... |
| period is not week or month | period must be 'week' or 'month'. |

## 5\. Command line

The command line is in cli.py. It reads a Strava export with parser.py, summarizes the runs with metrics.py, prints a table, and can save a CSV and a chart (plot.py).

**Usage**

sweatsheet FOLDER \[--monthly\] \[--out FILE.csv\] \[--plot FILE.png\] \[--last N\] \[--year YYYY\] \[--timezone ZONE\] \[--threshold X\] \[--min-previous-miles M\] \[--baseline-weeks N\] \[--gps\] \[--compare\] \[--compare-out FILE.csv\]

| Option | Meaning | Default |
| ----- | ----- | ----- |
| FOLDER | Strava export folder containing activities.csv | required |
| \--monthly | group by calendar month instead of week | weekly |
| \--out FILE.csv | save every period as a CSV | not saved |
| \--plot FILE.png | save a bar chart of miles per period | not saved |
| \--last N | number of recent periods to print and chart (at least 1) | 12 |
| \--year YYYY | print and chart one year instead of the recent periods | off |
| \--timezone ZONE | time zone used to place runs into days and weeks, e.g. America/Los\_Angeles | this computer's time zone |
| \--threshold X | warn when a week is more than this fraction above its baseline (0.30 = 30%) | 0.30 |
| \--min-previous-miles M | no warning when the baseline is below M miles (0 turns it off) | 10 |
| \--baseline-weeks N | baseline is the average of the previous N weeks | 1 (last week) |
| \--gps | also read the GPX/FIT files for GPS distances (slow: about a minute for \~800 runs) | off |
| \--compare | list each shown run's CSV distance next to its GPS distance (turns on \--gps) | off |
| \--compare-out FILE.csv | save the CSV-vs-GPS comparison of all runs (turns on \--gps) | not saved |

**Time zones:** Strava stores start times in UTC. sweatsheet assumes all runs happen in one time zone: this computer's time zone, or the one given with \--timezone. Runs recorded in another time zone (for example while traveling) may be counted on a different day or week.

**Screen output:** the number of runs read; a table (Start, Miles, Runs, Longest, Pace) with \! marking mileage-jump weeks; the pace trend; and the warning messages for the periods shown. Warnings are weekly only. With \--compare, a table of CSV and GPS miles per run follows, with \* marking runs that differ by more than 2%, and the overall differences.

**CSV columns, in order:** period\_start, total\_miles, run\_count, longest\_run\_miles, avg\_pace, warning. Every period is included, oldest first, even with \--last or \--year. warning is yes or empty.

**Comparison CSV columns (\--compare-out), in order:** date, name, csv\_miles, gps\_miles, diff\_miles, diff\_percent.

**Chart:** one bar per period, titled “Recent \- Weekly Mileage” or “\<year\> \- Weekly Mileage” (Monthly with \--monthly). Gray bars are normal weeks; white striped bars are mileage jumps. The legend gives the rule actually used, e.g. “Mileage jump (more than 30%)” or “Mileage jump (more than 25% above 4-week average)”. Gray and stripes are used instead of color so the chart prints clearly in black and white.

**Errors**

| Situation | What happens | Exit code |
| ----- | ----- | ----- |
| success | summary printed | 0 |
| a bad row in activities.csv | warning: skipped activities.csv line N ('\<run name\>'): ...; other rows are still used | 0 |
| a GPS file is missing or has no GPS points (with \--gps) | warning: ...; the run keeps its CSV distance | 0 |
| folder missing | error: folder not found: ... | 1 |
| no activities.csv | error: No activities.csv found in ... | 1 |
| no runs | error: No runs found in ... | 1 |
| \--year with no runs | error: no runs in YYYY | 1 |
| bad option (e.g. \--last 0, a negative \--threshold, \--baseline-weeks 0) | usage message | 2 |
| unknown time zone | sweatsheet: error: unknown time zone: ... | 2 |

Errors print one line to stderr, with no traceback. Section 2 lists the parser's other file errors (empty file, missing columns).

## 6\. Tests

*TODO: Test cases for other modules*

### Distance accuracy and pace

| Test | What it checks |
| :---- | :---- |
| test\_haversine\_one\_degree\_at\_equator | 1 degree of longitude on the equator is about 111,195 m (within 0.1%) |
| test\_three\_point\_gpx\_distance\_and\_pace | A 3-point track gives 2223.9 m (1.3819 mi) in 1200 s, pace 868.4 s/mi \= 14:28 |
| test\_pace\_exact\_mile | 1609.344 m in 480 s gives a pace of 480 s/mi \= 8:00 |
| test\_format\_pace\_rounds\_and\_handles\_none | 479.6 s formats as 8:00; no pace formats as \-- |

 

### Aggregation

| Test | What it checks |
| :---- | :---- |
| test\_weekly\_totals\_counts\_and\_longest | Monday-to-Sunday weeks: correct miles, run count and longest run; the next Monday starts a new week |
| test\_monthly\_totals | Runs are grouped by calendar month, including across a month boundary |
| test\_gap\_weeks\_are\_filled\_with\_zero | Weeks with no runs appear as zero-mile rows with no pace; fill\_gaps=False leaves them out |
| test\_period\_pace\_is\_distance\_weighted | 1 mi at 8:00 plus 3 mi at 10:00 gives 9:30 |
| test\_empty\_input\_gives\_empty\_summary | No runs gives an empty list |

 

### Weekly mileage warning

| Test | What it checks |
| :---- | :---- |
| test\_20\_to\_30\_warns | 20 to 30 miles gives one warning with a 50% increase |
| test\_20\_to\_21\_does\_not\_warn | 20 to 21 miles gives no warning |
| test\_exactly\_at\_threshold\_does\_not\_warn | 20 to 22 miles (exactly \+10%) gives no warning |
| test\_decrease\_does\_not\_warn | 30 to 10 miles gives no warning |
| test\_zero\_previous\_week\_does\_not\_crash\_or\_warn | A week after a 0-mile week has no baseline: no warning, no crash |

 

### Pace trend

| Test | What it checks |
| :---- | :---- |
| test\_pace\_trend\_faster\_slower\_steady | Slope sign, size (-30 s/mi per week) and labels for faster, slower and steady; one week gives no slope |
| test\_rolling\_pace\_window | Rolling pace averages the last N periods |

 

### Fault tolerance

| Test | What it checks |
| :---- | :---- |
| test\_single\_trackpoint\_gives\_clear\_error | One trackpoint gives a clear MetricsError |
| test\_empty\_track\_gives\_clear\_error | No trackpoints gives a clear MetricsError |
| test\_missing\_timestamps\_gives\_clear\_error | Trackpoints without times give a clear MetricsError |
| test\_backwards\_timestamps\_give\_clear\_error | Timestamps that go backwards give a clear MetricsError |
| test\_bad\_coordinates\_give\_clear\_error | A latitude of 95 gives a clear MetricsError |
| test\_zero\_distance\_run\_has\_no\_pace\_but\_is\_valid | A zero-distance run is valid with no pace; asking for its pace raises a clear error |
| test\_negative\_or\_nan\_values\_rejected | Negative or NaN distance is rejected when the record is created |

### Command line (test\_cli.py)

| Test | What it checks |
| ----- | ----- |
| test\_help\_works | \--help prints usage and exits 0 |
| test\_csv\_has\_right\_columns\_and\_values | CSV columns in order; a 20 mi week; a ride is ignored; pace 9:00 |
| test\_jump\_warning\_is\_printed\_and\_saved | 20 → 30 mi prints a 50% warning and writes yes |
| test\_monthly | \--monthly gives one January row of 50 mi |
| test\_late\_sunday\_run\_stays\_in\_sunday\_week | with \--timezone America/New\_York, Monday 2 AM UTC (Sunday 9 PM) counts in Sunday’s week |
| test\_timezone\_utc\_keeps\_monday | with \--timezone UTC, the same run stays on Monday and starts the next week |
| test\_unknown\_timezone\_exits\_2 | \--timezone Mars/Olympus exits 2 |
| test\_plot\_makes\_a\_png | \--plot creates a PNG file |
| test\_legend\_shows\_real\_threshold | the legend says 10%, 30%, or “25% above 4-week average” to match the settings |
| test\_missing\_folder\_gives\_error | missing folder exits 1 with error: folder not found |
| test\_no\_runs\_gives\_error | an export with only rides exits 1 |
| test\_bad\_row\_is\_skipped | a bad row prints a warning; the other runs are still read |
| test\_last\_must\_be\_positive | \--last 0 exits 2 |
| test\_year\_shows\_only\_that\_year | \--year 2026 shows only 2026; the CSV still has every week |
| test\_year\_with\_no\_runs\_gives\_error | \--year 2019 exits 1 |

