# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Python CLI scraper that queries the [Robotevents API](https://www.robotevents.com/api/v2/teams) for team data and exports to CSV. Input is via `--teams` flag or interactive prompt.

## Structure

```
scraper.py       # Single-module — entry point, API client, dedup, CSV writer
requirements.txt # requests, python-dotenv
.env             # ROBOTEVENTS_API_KEY (do not commit)
output.csv       # Generated output
```

## Running

```
pip install -r requirements.txt
python scraper.py
# or
python scraper.py --teams "471,2147,SCA"
```

## Architecture

### Data flow

```
input (CLI flag / stdin)
  → parse_teams_input()  — split comma/newline, strip, filter empties
  → parse_team_numbers() — strip + .upper() normalization
  → fetch_teams()        — chunked API requests (batch size 5 to work around server-side dedup bug)
  → deduplicate_teams()  — one row per team number; within same number, prioritize V5RC/VURC program
  → extract_csv_rows()   — map API fields to CSV columns
  → csv.writer → output.csv
```

### Key functions

| Function | Purpose |
|---|---|
| `load_api_key()` | Reads `ROBOTEVENTS_API_KEY` from `.env` |
| `parse_teams_input(raw)` | Splits comma/newline input into list of strings |
| `parse_team_numbers()` | Normalizes to uppercase |
| `fetch_teams(api_key, team_numbers)` | **Chunked** queries (BATCH=5) — the API silently drops teams in large batches; chunking prevents this |
| `deduplicate_teams(teams)` | Groups by `number` only (single row per team). Within a group, prefers `program.code` `V5RC`/`VURC` over others |
| `extract_csv_rows(teams)` | Maps `team_name`, `city`, `state`, `country`, `grade` etc. to CSV rows. Columns: `Number,Name,City,State,Country,Short Name,School,Sponsor,Grade,Checked In,Division` |

### Important notes

- **Chunk size is 5** — the Robotevents API has a server-side bug where teams are silently dropped in large batch queries. Keeping BATCH=5 avoids this.
- `deduplicate_teams` groups only by **team number** (not by program code). A team that exists in multiple programs (e.g., VIQRC + V5RC) will produce one row, preferring V5RC/VURC.
- Output uses `\r\n` line endings (standard CSV via `csv.writer` with `newline=""`).
