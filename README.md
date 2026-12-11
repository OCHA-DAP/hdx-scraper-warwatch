# Collector for War Watch Datasets
[![Build Status](https://github.com/OCHA-DAP/hdx-scraper-warwatch/actions/workflows/run-python-tests.yaml/badge.svg)](https://github.com/OCHA-DAP/hdx-scraper-warwatch/actions/workflows/run-python-tests.yaml)
[![Coverage Status](https://coveralls.io/repos/github/OCHA-DAP/hdx-scraper-warwatch/badge.svg?branch=main&ts=1)](https://coveralls.io/github/OCHA-DAP/hdx-scraper-warwatch?branch=main)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

This script publishes [War Watch](https://warwatch.ch)'s legal classification of armed
conflicts under international humanitarian law (IHL) to HDX as one global dataset,
`global-armed-conflict-classifications-ihl` (Jira: HDXPIPE-167).

War Watch publishes a ready-made export every weekend. The script downloads the
five CSVs, checks them, and republishes them unchanged as five resources:

| Source file | HDX resource |
|---|---|
| `warwatch_situations.csv` | `global_warwatch_situations.csv` |
| `warwatch_conflicts.csv` | `global_warwatch_conflicts.csv` |
| `warwatch_situations_by_country.csv` | `global_warwatch_situations_by_country.csv` |
| `warwatch_conflicts_by_country.csv` | `global_warwatch_conflicts_by_country.csv` |
| `warwatch_conflicts_history.csv` | `global_warwatch_conflicts_history.csv` |

`warwatch.json` is downloaded only to check row and country counts; it is not published.
The partner's `README.md` in the export documents every column.

### Checks

The run stops, and nothing is published, if:

- any column name contains `violat`. 
- a file's columns differ from those listed in `config/project_configuration.yaml`
- the situation or conflict row counts, or the number of countries, differ from
  `meta.counts` in `warwatch.json`
- an ISO3 code is not a known country

If War Watch adds, renames or removes a column, update the `columns` list in
`config/project_configuration.yaml` (and the test fixtures) after checking the change.

### Schedule

GitHub Actions runs every Monday at 06:00 UTC, after War Watch's weekend export, and
updates HDX every week. The HDX expected update frequency is every two weeks, as agreed
with the partner. The workflow emails the pipeline list on failure.

### Refreshing test fixtures

`tests/fixtures/input/` holds byte-exact copies of the export. To refresh them:

```shell
    cd tests/fixtures/input
    for f in warwatch_situations.csv warwatch_situations_by_country.csv warwatch_conflicts.csv warwatch_conflicts_by_country.csv warwatch_conflicts_history.csv warwatch.json; do curl -sSf -o $f "${WARWATCH_BASE_URL%/}/$f"; done
```

Then rerun the tests, and copy the generated `global_warwatch_*.csv` files into
`tests/fixtures/` as the new expected output, after checking the differences. Also
update the time period and country assertions in `tests/test_pipeline.py` and the
country list in `tests/conftest.py`.

## Development

### Environment

Development is currently done using Python 3.13. The environment can be created with:

```shell
    uv sync
```

This creates a .venv folder with the versions specified in the project's uv.lock file.

### Installing and running

For the script to run, you will need to have a file called
.hdx_configuration.yaml in your home directory containing your HDX key, e.g.:

    hdx_key: "XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX"
    hdx_read_only: false
    hdx_site: prod

 You will also need to supply the universal .useragents.yaml file in your home
 directory as specified in the parameter *user_agent_config_yaml* passed to
 facade in run.py. The collector reads the key
 **hdx-scraper-warwatch** as specified in the parameter
 *user_agent_lookup*.

 Alternatively, you can set up environment variables: `USER_AGENT`, `HDX_KEY`,
`HDX_SITE`, `EXTRA_PARAMS`, `TEMP_DIR`, and `LOG_FILE_ONLY`.

The source URL is not kept in the repository. Set the `WARWATCH_BASE_URL` environment
variable to the War Watch export folder before running; the pipeline stops if it is
missing. In GitHub Actions it comes from the `WARWATCH_BASE_URL` repository secret.

To run, execute:

```shell
    uv run python -m hdx.scraper.warwatch
```

### Pre-commit

pre-commit will be installed when syncing uv. It is run every time you make a git
commit if you call it like this:

```shell
    pre-commit install
```

With pre-commit, all code is formatted according to
[ruff](https://docs.astral.sh/ruff/) guidelines.

To check if your changes pass pre-commit without committing, run:

```shell
    pre-commit run --all-files
```

## Packages

[uv](https://github.com/astral-sh/uv) is used for package management.  If
you’ve introduced a new package to the source code (i.e. anywhere in `src/`),
please add it to the `project.dependencies` section of `pyproject.toml` with
any known version constraints.

To add packages required only for testing, add them to the
`[dependency-groups]`.

Any changes to the dependencies will be automatically reflected in
`uv.lock` with `pre-commit`, but you can re-generate the files without committing by
executing:

```shell
    uv lock --upgrade
```

## Project

[uv](https://github.com/astral-sh/uv) is used for project management. The project can be
built using:

```shell
    uv build
```

Linting and syntax checking can be run with:

```shell
    uv run ruff check
```

To run the tests and view coverage, execute:

```shell
    uv run pytest
```
