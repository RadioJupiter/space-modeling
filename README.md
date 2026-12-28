# Space modeling snippets

Small, runnable Python scripts for launch cadence, schedule slip, ISS passes, and a Kepler-III check on real exoplanet data. Built as a portfolio / Git practice project for SyncHeart-adjacent space data work.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Scripts (`src/`)

| Script | What it does | Data source |
|--------|----------------|-------------|
| `launch_cadence.py` | Counts launches per quarter for the top rocket families; writes `cadence.png` | [Launch Library 2](https://thespacedevs.com/llapi) (free, ~15 calls/hour) |
| `launch_slip.py` | Snapshots upcoming launches to `data/upcoming_YYYY-MM-DD.csv` (including `window_start`, `window_end`, and `net_precision` on new snapshots); `--diff A B` compares two snapshots and reports slip days, with placeholder dates listed separately | Launch Library 2 |
| `slip_history.py` | Summarizes slip across every consecutive pair of snapshots; writes `data/slip_summary.csv` and `slip_summary.png`. Counts only timed comparisons | Local snapshots |
| `slip_by_provider.py` | Aggregates slip per rocket (parsed from launch name, since older list-mode snapshots omit provider); writes `data/slip_by_provider.csv` and the chart `slip_by_provider.png` (rockets with 2+ observations). Counts only timed comparisons | Local snapshots |
| `slip_drift.py` | Cumulative NET drift per launch from first to last timed observation across all snapshots; writes `data/slip_drift.csv` and `slip_drift.png`. Timed NETs only | Local snapshots |
| `slip_by_lead.py` | Share of timed comparisons whose NET slipped, by lead time from the earlier snapshot to that snapshot's NET; writes `data/slip_by_lead.csv` and `slip_by_lead.png`. Timed NETs only | Local snapshots |
| `precision_by_lead.py` | Share of upcoming NETs that are timed (hour or better) vs day/month placeholders, by lead time to launch, per snapshot and pooled; writes `data/precision_by_lead.csv` and `precision_by_lead.png` | Local snapshots |
| `turnover.py` | Follows each still-upcoming launch into the next snapshot and classes the ones that left the list: timed NET already due (likely flew), timed NET still ahead, or placeholder NET; flags launches that later returned to the list. Writes `data/turnover.csv`, `data/turnover_left.csv` and `turnover.png` | Local snapshots |
| `iss_passes.py` | ISS rise / peak / set over Spring, TX for the next 48 hours (America/Chicago) | [CelesTrak](https://celestrak.org) TLEs via Skyfield |
| `kepler_check.py` | Fits `log(a / M^(1/3))` vs `log(P)` for confirmed exoplanets; Kepler predicts slope ≈ 2/3 | [NASA Exoplanet Archive TAP](https://exoplanetarchive.ipac.caltech.edu) |

### Run

```bash
python src/launch_cadence.py      # a few LL2 pages; stay under the free rate limit
python src/launch_slip.py         # writes today's CSV under data/
python src/launch_slip.py --diff data/upcoming_2026-11-02.csv data/upcoming_2026-11-09.csv
python src/slip_history.py        # slip summary table + chart across all snapshots
python src/slip_by_provider.py    # per-rocket slip table
python src/slip_drift.py          # cumulative drift per launch
python src/slip_by_lead.py        # slip rate by lead time to the earlier NET
python src/precision_by_lead.py   # how NET precision improves as launch nears
python src/turnover.py            # which launches left the upcoming list, and why
python -m pytest tests            # unit tests for the slip statistics and precision filter
python src/iss_passes.py
python src/kepler_check.py
```

Pass `--include-low-precision` to `launch_slip.py --diff` to also print placeholder and precision-change rows in the main listing (they are still labeled, and they are never mixed into the default summary tables).

## Rocket-shortage dataset (slip tracker)

`launch_slip.py` is meant to be run on a schedule (e.g. weekly). Each run freezes the public NET (no-earlier-than) date for every upcoming launch. Diffing two files measures how many days each launch slipped:

- **positive `slip_days`** → NET moved later (delay)
- **negative** → NET moved earlier
- launches that disappear between snapshots usually flew or were removed
- launches already flown (`Success` / `Failure` / `Partial Failure`) are dropped from the later snapshot

Over months this becomes your own delay dataset — useful for arguing about vehicle scarcity, pad congestion, or provider backlog without proprietary telemetry. Commit the CSVs (or store them as release artifacts) so the history is reproducible.

### Placeholder / precision filter

When Launch Library 2 only knows the day, month, quarter, or year of a launch, it publishes a placeholder NET such as `2026-11-30T00:00:00Z` ("sometime in November"). Swapping a placeholder for a real time — or a timed NET for a month-end date — can look like a multi-day "slip" that never happened.

Each NET is classed as `timed` (hour, minute, or second precision), `day`, or `coarse` (month or longer). A comparison only counts in the slip statistics when **both** NETs are timed. A *slip* is a timed NET moving later by at least 1 hour; smaller moves are T-0 refinements and are reported as minor adjustments. Precision changes and same-class placeholders are listed by `--diff` but excluded from `slip_summary.csv` and `slip_by_provider.csv`.

**Where precision comes from.** New snapshots (from this change onward) store LL2's own `net_precision` field, plus `window_start` and `window_end`, and use `mode=normal` so those fields are present. The three existing weekly snapshots (2026-11-02, 2026-11-09, 2026-11-16) were taken in list mode and do not have those columns, so a heuristic is used: a NET at exactly 00:00:00 UTC with a zero-length launch window (or no window recorded) is a placeholder (month-or-coarser if it falls on the last day of a month, otherwise day). The same heuristic, checked against the live `net_precision` field on 2026-11-16 in [Launch Delay Watch](https://github.com/RadioJupiter/launch-delay-watch), agreed on all 100 upcoming launches. A real launch scheduled at exactly 00:00:00 UTC with no window would be misread as a placeholder.

Reproduce the tables and chart from the committed snapshots:

```bash
python src/slip_history.py
python src/slip_by_provider.py
python src/slip_drift.py
python src/slip_by_lead.py
python src/turnover.py
```

### Current figures (nine weekly snapshots, 2026-11-02 to 2026-12-28)

Regenerated by `python src/slip_history.py` and `python src/slip_by_provider.py` against the committed CSVs (timed comparisons only; 22 unit tests pass):

| from | to | matched | timed | excluded | slipped | mean (d) | median (d) | max (d) |
|------|----|---------|-------|----------|---------|----------|------------|---------|
| 2026-11-02 | 2026-11-09 | 39 | 7 | 32 | 2 | 1.142 | 0.000 | 7.000 |
| 2026-11-09 | 2026-11-16 | 41 | 6 | 35 | 1 | 0.990 | 0.000 | 5.942 |
| 2026-11-16 | 2026-11-23 | 43 | 4 | 39 | 3 | 4.303 | 0.605 | 16.000 |
| 2026-11-23 | 2026-11-30 | 26 | 2 | 24 | 0 | 0.000 | 0.000 | 0.000 |
| 2026-11-30 | 2026-12-07 | 33 | 3 | 30 | 1 | 1.339 | 0.000 | 4.017 |
| 2026-12-07 | 2026-12-14 | 41 | 4 | 37 | 0 | 0.000 | 0.000 | 0.000 |
| 2026-12-14 | 2026-12-21 | 26 | 7 | 19 | 3 | 2.295 | 0.000 | 7.920 |
| 2026-12-21 | 2026-12-28 | 35 | 8 | 27 | 4 | 3.588 | 0.990 | 18.750 |

| rocket | observations | slipped | share | mean (d) | max (d) |
|--------|--------------|---------|-------|----------|---------|
| Mir | 1 | 1 | 1.000 | 7.000 | 7.000 |
| Long March 12 | 6 | 3 | 0.500 | 6.461 | 18.750 |
| Vega-C | 2 | 1 | 0.500 | 2.500 | 5.000 |
| Falcon 9 Block 5 | 10 | 7 | 0.700 | 2.494 | 7.920 |
| Ariane 62 | 3 | 1 | 0.333 | 1.333 | 4.000 |
| Soyuz 2.1b | 3 | 1 | 0.333 | 0.072 | 0.215 |
| H3-30 | 4 | 0 | 0.000 | 0.000 | 0.000 |
| Epsilon S | 3 | 0 | 0.000 | 0.000 | 0.000 |
| KAIROS | 3 | 0 | 0.000 | 0.000 | 0.000 |
| Long March 8A | 2 | 0 | 0.000 | 0.000 | 0.000 |
| Spectrum | 2 | 0 | 0.000 | 0.000 | 0.000 |
| Atlas V N22 | 1 | 0 | 0.000 | 0.000 | 0.000 |
| Kinetica 1 | 1 | 0 | 0.000 | 0.000 | 0.000 |

The 2026-11-23 to 2026-11-30 and 2026-12-07 to 2026-12-14 pairs had no timed slips; most rows were placeholders or precision changes (e.g. Kuaizhou 11 moved from a day placeholder to 2026-12-02 11:55Z). In the latest week (2026-12-21 to 2026-12-28) four timed launches slipped: Long March 12 SatNet LEO Group TBD? by 18.8 d (2026-12-28 20:00Z to 2027-01-16 14:00Z), Vega-C IRIDE 1 by 5.0 d, Falcon 9 Starlink Group 15-19 by 3.0 d, and Falcon 9 USSF-494 by 2.0 d. Three other matched launches changed precision and are not counted as slips: Ariane 62 Metop-SG B1 and Falcon 9 NROL-195 went from a timed NET to a month placeholder, and H3-22 JSDF SDA satellite went from a month placeholder to a timed NET. The sample is still small and most upcoming rows are month- or year-end placeholders.

Cumulative drift (`slip_drift.py`, 25 launches with 2+ timed observations): Long March 12 | SatNet LEO Group 31 moved from 2026-11-24 to 2026-12-14 (+20.0 d); Long March 12 | SatNet LEO Group TBD? +18.8 d; Falcon 9 Starlink Group 15-19 +10.9 d; Mir | Demo Flight +7.0 d; Falcon 9 USSF-317 +5.9 d; Vega-C | IRIDE 1 +5.0 d.

![drift](slip_drift.png)

### Slip by lead time (`slip_by_lead.py`)

Timed comparisons pooled across the eight weekly gaps, bucketed by days from the earlier snapshot date (00:00 UTC) to that snapshot's NET:

| lead time | timed | slipped | share | mean (d) | median (d) | max (d) |
|-----------|-------|---------|-------|----------|------------|---------|
| 0-7 d | 5 | 5 | 1.000 | 5.217 | 5.000 | 7.000 |
| 7-14 d | 14 | 9 | 0.643 | 3.846 | 0.993 | 18.750 |
| 14-30 d | 14 | 0 | 0.000 | 0.000 | 0.000 | 0.000 |
| 30+ d | 8 | 0 | 0.000 | 0.000 | 0.000 | 0.000 |

All 14 timed slips so far happened when the earlier NET was less than 14 days away. None of the 22 timed comparisons with a lead of 14 days or more slipped. The 0-7 d bucket is only five comparisons, so the 100% share is a small sample, but the split between under two weeks and two weeks or more is consistent across these snapshots.

![slip by lead](slip_by_lead.png)

### List turnover (`turnover.py`)

Launches that were still upcoming in one snapshot but missing from the next, by why they left:

| from | to | upcoming before | stayed | left | timed, already due | timed, still ahead | placeholder | new in list |
|------|----|-----------------|--------|------|--------------------|--------------------|-------------|-------------|
| 2026-11-02 | 2026-11-09 | 48 | 40 | 8 | 3 | 0 | 5 | 10 |
| 2026-11-09 | 2026-11-16 | 49 | 42 | 7 | 4 | 0 | 3 | 8 |
| 2026-11-16 | 2026-11-23 | 49 | 43 | 6 | 4 | 0 | 2 | 7 |
| 2026-11-23 | 2026-11-30 | 50 | 27 | 23 | 9 | 0 | 14 | 23 |
| 2026-11-30 | 2026-12-07 | 49 | 33 | 16 | 4 | 0 | 12 | 17 |
| 2026-12-07 | 2026-12-14 | 50 | 44 | 6 | 4 | 0 | 2 | 6 |
| 2026-12-14 | 2026-12-21 | 47 | 27 | 20 | 5 | 0 | 15 | 23 |
| 2026-12-21 | 2026-12-28 | 49 | 35 | 14 | 7 | 0 | 7 | 15 |

Across eight weekly gaps, 100 launches left the list: 40 had a timed NET that was already due (most likely flew) and 60 had only a placeholder NET. None left with a timed NET still in the future. Eight of the placeholder departures (New Glenn Blue Ring-1, Epsilon S JV-LOTUSat-1, PSLV-XL TDS-01, LVM-3 Gaganyaan-1, Falcon 9 BlueBird 14-16, Spectrum AT-Astra, Falcon 9 NROL-195, Vikram-I NILA III & SCOPE) came back in a later snapshot, which shows that a placeholder launch can drop off the 50-row list without flying or being cancelled.

![turnover](turnover.png)

## Notes

- Launch Library 2 free tier is rate-limited (~15 requests/hour). Cadence is capped at 4 pages; slip uses one call (`mode=normal`, limit=50).
- Space-Track.org is *not* used here (needs an account). Swap CelesTrak for Space-Track if you need the full catalog.
- Outputs are regenerated from live APIs; charts and CSVs in this tree are examples from the first run. Slip tables and `slip_summary.png` are regenerated from the committed weekly snapshots with the precision filter applied.

## License

MIT — data remains under each provider's terms.
