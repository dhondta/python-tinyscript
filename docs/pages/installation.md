# Installation

## Requirements

Tinyscript requires Python 3.10 or later (`requires-python = ">=3.10,<4"`). Its continuous integration tests it on Python 3.10 to 3.13 on Ubuntu, and on Python 3.10 and 3.13 on macOS and Windows.

It works on Linux, macOS and Windows. A few features are platform-specific (e.g. `--syslog` is only added on Linux).

-----

## Installing with Pip

Tinyscript is available on [PyPI](https://pypi.org/project/tinyscript/):

```sh
pip install tinyscript
```

Installing in a virtual environment, or with [`pipx`](https://pipx.pypa.io/) for the [`tsm`](cli/tsm.md) command alone, is recommended:

```sh
python3 -m venv ~/.venvs/tinyscript
~/.venvs/tinyscript/bin/pip install tinyscript
```

To install the development version from GitHub:

```sh
pip install git+https://github.com/dhondta/python-tinyscript.git
```

The package installs:

- the `tinyscript` Python package, used with `from tinyscript import *`;
- the [`tsm`](cli/tsm.md) command (Tiny Scripts Manager), for creating scripts from a template and installing scripts from remote sources.

-----

## System dependencies

Most features only need Python packages, which Pip installs automatically. A few rely on system libraries or programs:

**Feature** | **Needs** | **Debian/Ubuntu package**
--- | --- | ---
File type checks (`ts.is_filetype`, `ts.file_type`, `ts.file_mimetype`, ...) | `libmagic` | `libmagic1`
Help formatted with `__docformat__` set to `html`, `rst` or `textile` | [Pandoc](https://pandoc.org/) (`pandoc` in the `PATH`) | `pandoc`
PDF [reports](reporting.md) | Pango, used by [WeasyPrint](https://weasyprint.org/) | `libpango-1.0-0`, `libpangoft2-1.0-0`
[Notifications](utility.md#displaying-notifications) | a notification backend supported by [`plyer`](https://github.com/kivy/plyer) | e.g. `libnotify-bin`
[Hotkeys](utility.md#hot-keys) | a graphical session supported by [`pynput`](https://github.com/moses-palmer/pynput) (X11 on Linux) | -
[Signed sources](cli/tsm.md#signed-sources) of `tsm` | [GnuPG](https://gnupg.org/) (`gpg`) | `gnupg`
[`code.patch`, `code.unpatch` and `code.Patch`](enhancements.md#code) | the `patch` command | `patch`

For instance, on Debian or Ubuntu:

```sh
sudo apt-get update && sudo apt-get install -y gnupg libmagic1 pandoc patch libpango-1.0-0 libpangoft2-1.0-0
```

On macOS, with [Homebrew](https://brew.sh/):

```sh
brew install gnupg libmagic pandoc pango
```

!!! note "Pango on macOS"

    If WeasyPrint does not find Pango, set `DYLD_FALLBACK_LIBRARY_PATH` to the libraries of Homebrew before running the tool (e.g. `export DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib`).

On Windows, `gpg` and `patch` are provided with [Git for Windows](https://gitforwindows.org/) (in `usr\bin`, which must be in the `PATH`).

!!! tip "Lazy loading"

    Heavy dependencies are loaded lazily: WeasyPrint is only imported when `report_func` is used with the PDF output, and `asciistuff` only when a banner is displayed. A script that does not use these features does not need their system libraries.

-----

## Checking the installation

```console
$ python -c "from tinyscript import *; print(ts.__version__)"
2.0.0
$ tsm --version
2.0.0
```

The exact version numbers depend on the release you installed.

-----

## Upgrading from 1.x

Tinyscript 2.0.0 keeps the same helpers, preimported modules and `initialize(...)` parameters as 1.32.4. However, it does not install the following packages anymore, as it now includes the few features it used from them:

`coloredlogs`, `dicttoxml`, `json2html`, `netifaces`, `patchy`, `pypandoc`, `python-magic`, `setuptools`, `terminaltables`, `toml`

A tool that imports one of them **by itself** (e.g. `import toml`) must now have it installed, or use the related helper instead:

**Package** | **Replacement**
--- | ---
`dicttoxml` | `ts.dict2xml`
`json2html` | `ts.dict2html`
`python-magic` | `ts.magic`
`terminaltables` | `ts.BorderlessTable` (for tables without borders)
`toml` | `ts.dict2toml` for writing, `ts.toml_config` for reading a file

-----

## Upgrading and uninstalling

```sh
pip install --upgrade tinyscript
pip uninstall tinyscript
```

Uninstalling does not remove the [`tsm`](cli/tsm.md) configuration folder (`~/.config/tinyscript` on Linux), which holds the list of sources and the scripts cache.
