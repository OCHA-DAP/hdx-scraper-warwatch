# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Publishes War Watch's (Geneva Academy) legal classification of armed conflicts under IHL to
HDX (Jira: HDXPIPE-167). The source is a static regenerated every weekend: five CSVs
(UTF-8 with BOM, `|` for multi-valued cells, M49 codes zero-padded) plus `warwatch.json`.

Output: one global dataset, `global-armed-conflict-classifications-ihl`, owned by the `hdx`
org for now, with the five CSVs republished unchanged as `global_warwatch_*.csv`. It is
located on the countries where hostilities take place (not party-only countries) so it
appears on their country pages. No regional or country split: see
`docs/decisions/0001-one-global-dataset.md`.

## Commands

Environment setup (Python 3.13, managed with `uv`):

```shell
uv sync
```

Run the pipeline (requires `~/.hdx_configuration.yaml` with an HDX key, and `~/.useragents.yaml`
with a `hdx-scraper-warwatch` entry — see README.md):

```shell
uv run python -m hdx.scraper.warwatch
```

Run all tests (with coverage, configured in `pyproject.toml`):

```shell
uv run pytest
```

Lint and format:

```shell
uv run ruff check
uv run ruff format
```

Pre-commit (runs ruff on every commit once installed):

```shell
pre-commit install
pre-commit run --all-files
```

Build:

```shell
uv build
```

Adding a dependency: add it to `project.dependencies` in `pyproject.toml` (or `[dependency-groups]`
for test-only deps), then run `uv lock --upgrade` to refresh `uv.lock` (pre-commit also does this
automatically on commit).

## Architecture

- `__main__.py` — copier's standard orchestration: `Retrieve`, `Pipeline`, then
  `update_from_yaml` with `hdx_dataset_static.yaml` and `create_in_hdx`.
- `pipeline.py` — `Pipeline.generate_dataset()`: downloads `warwatch.json` (for counts only)
  and each CSV, reads every value as text (keeps M49 leading zeros), strips whitespace, and
  checks forbidden columns, exact column lists, row counts against `meta.counts`, and ISO3
  codes. Any failed check raises `ValueError` so nothing is published. Time period runs from
  the 2023-07-01 monitoring baseline to `meta.generated_at`.
- `config/project_configuration.yaml` — source URL, dataset name and title, tags, and per
  resource: source file, HDX name, description, expected columns and the `meta.counts` key.
- `config/hdx_dataset_static.yaml` — licence, caveats, notes, maintainer, org, frequency.
- `tests/` — replays `tests/fixtures/input/` (byte-exact copies of the export) and compares
  the output CSVs with `tests/fixtures/global_warwatch_*.csv`. `test_checks_fail` edits a
  copy of the fixtures to trigger each check.

## Code Style

- Formatted with `ruff` via pre-commit hooks. After changing any Python code, run:

```bash
pre-commit run --all-files
```

- Python ≥ 3.13

## Collaboration Style

- Be objective, not agreeable. Act as a partner, not a sycophant. Push back when you disagree, flag
  tradeoffs honestly, and don't sugarcoat problems.
- Keep explanations brief and to the point.
- Don't rely on recalled knowledge for facts that could be stale (API behaviour, library versions,
  external systems). Search or read the actual source first. If you lack verified information, say
  so rather than speculate.

## Scope of Changes

When fixing a bug or addressing PR feedback, change only what is necessary to resolve the specific
issue. Do not refactor surrounding code, rename variables, adjust formatting, or make improvements
in the same commit unless they are directly required by the fix. Unrelated changes obscure the
intent of the fix and complicate review and blame.

## Decision Records

Non-trivial design decisions are recorded in `docs/decisions/` (see `docs/decisions/README.md`) —
the distilled decision, not the full planning narrative, belongs here.
