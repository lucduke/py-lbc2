# AGENTS.md — py-lbc2

## Project

Leboncoin.fr car listing scraper (Porsche 911). Scrapes HTML, extracts data from Next.js `__NEXT_DATA__`, stores in SQLite, exports stats to CSV.

## Package & Entry Points

- **Package**: `src/lbc2/` — modules: `scraper`, `dao`, `models`, `config`
- **Run**: `python -m lbc2 --grab-data` (scrape + save to DB)
- **Run**: `python -m lbc2 --stats` (export aggregated stats to CSV)

## Tooling

- **Package manager**: `uv` (see `uv.lock`)
- **Python**: 3.14 (see `.python-version`)
- **No tests, linter, formatter, or type checker configured**

## Config & Environment

- `.env` (gitignored) provides `URL`, `DATABASE_PATH`, `STATISTICS_FILE`
- `config.py` calls `load_dotenv()` at import time — env vars are module-level constants
- SQLite DB auto-created on first run (`.db` extension, gitignored)

## Architecture Notes

- `scraper.py`: fetches pages with retries, parses `__NEXT_DATA__` JSON from Next.js SSR
- `dao.py`: SQLite CRUD via `CarDAO`, WAL mode, auto-computes `duration_on_site` and `price_variation`
- `models.py`: frozen `Annonce` dataclass + console formatter
- Pagination requires `ref_id` from first page response

## Conventions

- French comments/docstrings throughout
- No existing test suite — write tests from scratch if needed
- No CI or pre-commit hooks
