# Tinyscript

Tinyscript is a **development kit** for quickly writing short, simple and nice-looking command-line tools in Python. It builds on [`argparse`](https://docs.python.org/3/library/argparse.html) and takes care of what every tool needs but nobody wants to rewrite: argument parsing and help formatting, a colored logger, common imports, and optional debugging and convenience features (stepping, timing, progress bars, interaction, reports, ...).

Unlike frameworks such as [`click`](https://click.palletsprojects.com), [`cement`](https://builtoncement.com/) or [`docopt`](http://docopt.org), it does not introduce a new paradigm: a Tinyscript tool is a plain `argparse` script with most of the boilerplate removed.

```sh
pip install tinyscript
```

-----

## A tool in a few lines

```python
#!/usr/bin/env python
from tinyscript import *

__author__  = "John Doe"
__version__ = "1.0"

if __name__ == '__main__':
    parser.add_argument("string", help="string to be displayed")
    initialize()
    logger.info(args.string)
```

The star import provides a ready-to-use `parser`, and `initialize()` parses the arguments, formats the help message from the metadata and configures the `logger`:

```console
$ python test.py --help
test.py 1.0
Author: John Doe

usage: test.py [-h] [--help] [-v] string

positional arguments:
  string    string to be displayed

extra arguments:
  -h               show usage message and exit
  --help           show this help message and exit
  -v, --verbose    verbose mode (default: False)

$ python test.py "Hello World!"
01:02:03 [INFO] Hello World!
```

The bundled [Tiny Scripts Manager](cli/tsm.md) creates such a script from a template in one command: `tsm new test`.

-----

## What you get

The whole machinery holds in two lines: the **star import** (`from tinyscript import *`) and the call to **`initialize(...)`**.

The star import brings:

- a [proxy parser](internals.md#proxy-parser) that collects your argument definitions, so that you never have to set up an `ArgumentParser` yourself;
- a [preconfigured colored logger](internals.md#pre-configured-colored-logger);
- [preimported modules](internals.md#pre-imports), some of them [enhanced](enhancements.md) with extra functions;
- hundreds of [helpers](helpers.md), grouped under the `ts` namespace (type checks, argument types, data conversions, paths, bruteforce generators, ...).

`initialize(...)` then turns on the [features](utility.md) you ask for, each adding its own command-line options:

**Feature** | **Enabled with** | **Adds**
--- | --- | ---
[Configuration file](utility.md#using-a-configuration-ini-file) | `add_config=True` | `-r`/`--read-config`, `-w`/`--write-config`
[Demonstration](utility.md#playing-a-demo) | `add_demo=True` | `--demo`
[Interaction](utility.md#interacting-during-the-execution) | `add_interact=True` | `--interact`, `--host`, `--port`
[Notifications](utility.md#displaying-notifications) | `add_notify=True` | `-n`/`--notify`
[Progress bar](utility.md#displaying-progress) | `add_progress=True` | `-p`/`--progress`
[Stepping](utility.md#stepping-the-execution) | `add_step=True` | `--step`
[Timing](utility.md#timing-the-execution) | `add_time=True` | `--stats`, `--timings`
[Version](utility.md#adding-the-version-option) | `add_version=True` | `--version`
[Wizard](utility.md#starting-a-wizard) | `add_wizard=True` | `-w`/`--wizard`
[Reporting](utility.md#easy-reporting) | `report_func=...` | `--output`, `--title`, `--css`, `--theme`, `--filename`
[Extended logging](shaping.md#extended-logging-options) | `ext_logging=True` | `-f`/`--logfile`, `-r`/`--relative`, `-s`/`--syslog`
[Multi-level verbosity](shaping.md#multi-level-debugging) | `multi_level_debug=True` | `-v` to `-vvv`

The [reference page](reference.md) lists every parameter, metadata field and constant in one place.

-----

## Where to go next

- **New to Tinyscript?** Follow the [installation](installation.md) and [quick start](quickstart.md) pages, then read [Building a tool](usage.md).
- **Shaping the help message?** See [Tool shaping](shaping.md).
- **Looking for a function?** Browse the [helpers](helpers.md) and [enhanced modules](enhancements.md).
- **Want to see real tools?** Check the [examples](examples/simple-script.md) and the [script gallery](examples-rl/gallery.md).

-----

## Rationale

This library was born from the need to build tools efficiently, without redefining the same things (logging, argument parsing, help formatting) over and over. The author has used it for many tools at work and during cybersecurity and programming competitions, where it proved very useful for rapid development.

!!! note "About the star import"

    [PEP 8](https://peps.python.org/pep-0008/#imports) advises against wildcard imports. Tinyscript deliberately relies on one, covering a large scope, to keep tools short. This trade-off pays off after a few tools, once you notice how much repeated code (parser setup, logging configuration, help shaping) it removes.
