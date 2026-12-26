# Contributing

Contributions are welcome: bug reports, feature ideas, documentation improvements and pull requests. Please use the [GitHub repository](https://github.com/dhondta/python-tinyscript).

-----

## Reporting issues

Open an [issue](https://github.com/dhondta/python-tinyscript/issues) with:

- the Tinyscript version (`python -c "from tinyscript import *; print(ts.__version__)"`), the Python version and the OS;
- a minimal script that reproduces the problem, and the command line used;
- the full output, including the traceback.

-----

## Development setup

```sh
git clone https://github.com/dhondta/python-tinyscript.git
cd python-tinyscript
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
pip install pytest pytest-cov
```

Some tests need system dependencies, e.g. Pandoc for the help formatting (see [Installation](installation.md#system-dependencies)).

The code lives under `src/tinyscript/`:

**Path** | **Content**
--- | ---
`__init__.py` | the star import: gathers the features, helpers, parser and preimports
`parser.py` | `initialize(...)` and the proxy parser
`argreparse.py` | the customized `ArgumentParser`, help formatting and option clash handling
`features/` | the features enabled by `initialize(...)` (logging, stepping, timing, progress, interaction, notifications, hotkeys, signal handlers)
`helpers/` | the helpers attached to `ts`
`preimports/` | the list of preimported modules and the [enhanced modules](enhancements.md)
`report/` | the [report](reporting.md) classes
`template.py` | the script template used by `tsm new`
`__main__.py` | the [`tsm`](cli/tsm.md) command

See [How it works](internals.md) for the mechanisms behind the star import and `initialize(...)`.

-----

## Running the tests

The tests are under `tests/`, with one file per module (e.g. `test_helpers_path.py`):

```sh
pytest
pytest --cov=tinyscript
pytest tests/test_helpers_path.py -k "test_path"
```

The test settings (`pythonpath = ["src"]`, warning filters) and the coverage settings are in `pyproject.toml`, in the `[tool.pytest.ini_options]`, `[tool.coverage.run]` and `[tool.coverage.report]` tables.

-----

## Building the documentation

The documentation is an [MkDocs](https://www.mkdocs.org/) site with the Material theme, built by [Read the Docs](https://python-tinyscript.readthedocs.io). The pages are under `docs/pages/` and the configuration in `docs/mkdocs.yml`.

```sh
pip install -r docs/requirements.txt
mkdocs serve -f docs/mkdocs.yml            # live preview on http://127.0.0.1:8000
mkdocs build --strict -f docs/mkdocs.yml   # fails on broken links
```

When adding a feature or a helper, please document it on the relevant page (and in the [reference](reference.md) for a new `initialize(...)` parameter, metadata field or constant).

-----

## Continuous integration

The GitHub Actions workflow `.github/workflows/python-package.yml` runs on every push, whatever the branch, on pull requests to `main` from forks, and on demand (*Run workflow* on the Actions page):

- **build**: installs the package and runs the tests on Ubuntu, for each supported Python version (3.10 to 3.13), with coverage on `main`;
- **other-platforms**: runs the tests on macOS and Windows, with Python 3.10 and 3.13; a failure on Windows does not block the release;
- **coverage**: on pushes to `main` and manual runs from it, makes the coverage badge from the Python 3.13 test run and pushes it, alone, to the `coverage-badge` branch (the workflow never commits to `main`);
- **deploy**: on pushes to `main` and manual runs from it, builds the package and publishes it to [PyPI](https://pypi.org/project/tinyscript/) when the version in `src/tinyscript/VERSION.txt` is not on PyPI yet.

The workflow `.github/workflows/security.yml` audits the dependencies (see [Security](#security)).

The workflow `.github/workflows/scripts-list.yml` publishes `docs/scripts.list`, the default source of [`tsm`](cli/tsm.md), on every push to `main`, daily and on demand: it sets the SHA256 hash of each script (`tsm sign-list --no-sign`), and if the result differs from the published list, signs it with a signing subkey of the [author's key](cli/tsm.md#signed-sources) (secrets `SCRIPTS_SIGNING_KEY` and `SCRIPTS_SIGNING_PASSPHRASE`), checks the signature with the key bundled with Tinyscript, and pushes the list and its signature, alone, to the `scripts-list` branch. The daily run follows the gists that are updated without changing the list.

-----

## Pull requests

1. Fork the repository and create a branch from `main`.
2. Add tests for the change, and make sure `pytest` passes.
3. Update the documentation, and check it with `mkdocs build --strict`.
4. Open a pull request describing the change and its motivation.

-----

## Security

Please do not report security vulnerabilities in public issues. See the [security policy](https://github.com/dhondta/python-tinyscript/blob/main/SECURITY.md): report them privately through GitHub's [private vulnerability reporting](https://github.com/dhondta/python-tinyscript/security/advisories/new) (the repository's *Security* tab, then *Report a vulnerability*). Only the latest release is supported with security fixes.

The dependencies are audited for known vulnerabilities with [pip-audit](https://github.com/pypa/pip-audit) by the `security` workflow (`.github/workflows/security.yml`), on every push and pull request to `main` and weekly, separately from the build so that a new advisory never blocks a release. [Dependabot](https://docs.github.com/en/code-security/dependabot) (`.github/dependabot.yml`) opens the security updates of the dependencies, and groups the updates of the GitHub Actions in a monthly pull request.
