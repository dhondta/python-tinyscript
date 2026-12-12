# Installation

## Requirements

Tinyscript requires Python 3.10 or later (`requires-python = ">=3.10,<4"`). Its continuous integration tests it on Python 3.10 to 3.13 on Ubuntu.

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
File type checks (`ts.is_filetype`, `ts.file_type`, `ts.file_mimetype`, ...) | `libmagic`, used by [`python-magic`](https://pypi.org/project/python-magic/) | `libmagic1`
Help formatted with `__docformat__` set to `html`, `rst` or `textile` | [Pandoc](https://pandoc.org/), used by [`pypandoc`](https://pypi.org/project/pypandoc/) | `pandoc`
PDF [reports](reporting.md) | Pango, used by [WeasyPrint](https://weasyprint.org/) | `libpango-1.0-0`, `libpangoft2-1.0-0`
[Notifications](utility.md#displaying-notifications) | a notification backend supported by [`plyer`](https://github.com/kivy/plyer) | e.g. `libnotify-bin`
[Hotkeys](utility.md#hot-keys) | a graphical session supported by [`pynput`](https://github.com/moses-palmer/pynput) (X11 on Linux) | -
[Signed sources](cli/tsm.md#signed-sources) of `tsm` | [GnuPG](https://gnupg.org/) (`gpg`) | `gnupg`

For instance, on Debian or Ubuntu:

```sh
sudo apt-get update && sudo apt-get install -y gnupg libmagic1 pandoc libpango-1.0-0 libpangoft2-1.0-0
```

!!! tip "Lazy loading"

    Heavy dependencies are loaded lazily: WeasyPrint is only imported when `report_func` is used, and `asciistuff` only when a banner is displayed. A script that does not use these features does not need their system libraries.

-----

## Checking the installation

```console
$ python -c "from tinyscript import *; print(ts.__version__)"
1.32.2
$ tsm --version
1.32.2
```

The exact version numbers depend on the release you installed.

-----

## Upgrading and uninstalling

```sh
pip install --upgrade tinyscript
pip uninstall tinyscript
```

Uninstalling does not remove the [`tsm`](cli/tsm.md) configuration folder (`~/.config/tinyscript` on Linux), which holds the list of sources and the scripts cache.
