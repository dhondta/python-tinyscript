# Building a tool

This page describes, step by step, how a Tinyscript tool is put together. For a hands-on walkthrough, see the [quick start](quickstart.md) first.

![Creating a tool in six steps](img/create-tool.png)

A Tinyscript tool always follows the same structure:

```python
from tinyscript import *            # 1. star import: parser, logger, preimports, helpers

__author__  = "John Doe"            # 2. metadata
__version__ = "1.0"

CONSTANT = "..."                    # 3. optional constants tuning Tinyscript (formats, banner, ...)

def at_exit():                      # 4. optional exit handlers
    ...

if __name__ == '__main__':
    parser.add_argument(...)        # 5. arguments
    initialize(...)                 # 6. initialization: parsing, logging, features
    ...                             # 7. logic, using args and logger
```

-----

## Creation

The [`tsm`](cli/tsm.md) command creates a script from a [template](https://github.com/dhondta/python-tinyscript/blob/main/src/tinyscript/template.py):

```sh
tsm new my-tool
```

This writes `my-tool.py` with placeholders marked by `TODO` comments:

???+ example "`my-tool.py`"

    ```python
    #!/usr/bin/python3
    from tinyscript import *
    # TODO: fill in imports


    __author__     = "John Doe"
    __email__      = "john.doe@example.com"
    __version__    = "1.0"
    __copyright__  = "J. Doe"
    __license__    = "agpl-3.0"
    #__reference__ = ""
    #__source__    = ""
    #__training__  = ""
    # TODO: fill in the docstring
    __doc__ = """
    This tool ...
    """
    # TODO: fill in examples
    __examples__ = [""]


    if __name__ == '__main__':
        # TODO: add arguments
        initialize()
        # TODO: write logic here
    ```

The `--target` (`-t`) option adds an import and a code skeleton for a bot from the [PyBots library](https://github.com/dhondta/python-pybots); it accepts `pybots.HTTPBot`, `pybots.JSONBot` and `pybots.TCPBot`:

```sh
tsm new my-bot --target pybots.JSONBot
```

-----

## Metadata

The metadata fields are *dunders* set at the top of the script. Tinyscript reads them from the script's global scope to build the help message:

**Field** | **Purpose**
--- | ---
`__author__` | author's name
`__email__` | author's email address, displayed next to the name
`__version__` | version, displayed after the tool name (and by `--version` if enabled)
`__doc__` | description of the tool, displayed after the metadata fields
`__examples__` | list of example arguments (without the tool name), displayed in the epilog and used by `--demo`
`__copyright__` | copyright text, or a tuple `(text, start_year[, end_year])`
`__license__` | license short name (e.g. `"agpl-3.0"`), expanded to its full name
`__contributors__` | list of dictionaries with keys `author`, `email` and `reason`
`__credits__` | credits text
`__reference__` / `__source__` / `__training__` | free text fields for a book, a course, a source, ...
`__script__` | name displayed at the top of the help (defaults to the script's filename)
`__details__` | list of extra help texts for [multi-level help](shaping.md#multi-level-help)
`__docformat__` | [markup language](shaping.md#help-message-styling) of the help texts

The [reference](reference.md#metadata-fields) lists all supported fields, including the less common ones (`__status__`, `__banner__`, `__requires__`, `__example_limit__`).

!!! note "Processed fields"

    The copyright is either a text or a tuple with the text and the starting year (and optionally the ending year, which defaults to the current year):

    ```pycon
    >>> from tinyscript import *
    >>> ts.copyright("test")
    '© 2026 test'
    >>> ts.copyright("test", 2019)
    '© 2019-2026 test'
    ```

    In a script, it is thus defined as `__copyright__ = ("test", 2019)`.

    The license is given by its short name. To list the supported short names:

    ```pycon
    >>> ts.list_licenses()
    ['afl-3.0', 'agpl-3.0', ..., 'zlib']
    ```

    An unknown short name is displayed as is.

-----

## Arguments

`parser` is a *proxy*: it records the calls made to it and replays them on a real `ArgumentParser` when `initialize(...)` runs (see [how it works](internals.md#proxy-parser)). It accepts the whole [`argparse` API](https://docs.python.org/3/library/argparse.html): `add_argument`, `add_argument_group`, `add_mutually_exclusive_group`, `add_subparsers`, ...

```python
parser.add_argument("target", type=ts.ip_address, help="target host")
parser.add_argument("-p", "--port", type=ts.port_number, default=80, help="target port")
group = parser.add_mutually_exclusive_group()
group.add_argument("--tcp", action="store_true", help="use TCP")
group.add_argument("--udp", action="store_true", help="use UDP")
```

On top of `argparse`, Tinyscript adds:

- **Argument types**: many [ready-made validators](helpers.md#common-argument-types) (`ts.file_exists`, `ts.pos_int`, `ts.ip_address`, `ts.json_config`, ...) to use with `type=...`. They raise a clear error when the input is invalid, so most validation happens while parsing.
- **Notes**: `note="..."` adds a line starting with `NB:` under the help of an argument.
- **Argument groups ordering**: `add_argument_group(..., before="...")` or `after="..."` (see [Tool shaping](shaping.md#argument-groups-ordering)).
- **Subcommand categories**: `add_parser(..., category="...")` (see [Tool shaping](shaping.md#subparser-choices-sorted-per-category)).
- **Context managers**: subparsers can be used in a `with` block, which keeps the code of each subcommand visually grouped:

```python
commands = parser.add_subparsers(dest="command", help="command to be executed")
with commands.add_parser("encrypt", help="encrypt a message") as enc:
    enc.add_argument("message")
with commands.add_parser("decrypt", help="decrypt a message") as dec:
    dec.add_argument("message")
initialize()
```

The options of the features (`-v`, `--progress`, `--stats`, ...) can also be given after a subcommand: `tool.py encrypt -v hello` works like `tool.py -v encrypt hello`. They are not repeated in the help of the subcommands, and an option that a subcommand defines itself takes precedence. Only the options that output something and exit (`--help`, `--version`, ...) and `-w`/`--write-config` must come before the subcommand.

!!! warning "Option name clashes"

    The features enabled by `initialize(...)` add their own options (`-v`, `-h`, `--step`, ...). Your arguments always take precedence: if one of yours uses the same name, the feature's option is renamed (e.g. `--verbose` becomes `--verbose-mode`) or loses its short form. The [reference](reference.md#option-name-clashes) gives every renaming.

-----

## Initialization

`initialize(...)` does the heavy lifting:

1. it builds the real parser from the recorded calls and adds the options of the enabled features;
2. it parses the command line into the global `args` (and replaces `parser` with the real parser);
3. it elevates privileges if `sudo=True`;
4. it configures the global `logger`;
5. it sets up the features (interaction, notifications, progress bar, stepping, timing, hotkeys) and displays the banner if relevant;
6. it registers the exit handler that triggers the [exit handlers](#exit-handlers) and post-actions (report, time statistics).

Its keyword arguments are grouped in two families.

The **features**, each adding options to the tool:

**Argument** | **Purpose**
--- | ---
`add_banner=True` | display an ASCII art banner at startup
`add_config=True` | add options to read and write the arguments from/to an INI file
`add_demo=True` | add `--demo`, which runs a random example from `__examples__`
`add_interact=True` | add options to open an interactive Python console during the execution
`add_notify=True` | add `-n`/`--notify`, which displays log messages as desktop notifications
`add_progress=True` | add `-p`/`--progress`, which enables progress bars
`add_step=True` | add `--step`, which pauses the execution at `step()` calls and `Step` blocks
`add_time=True` | add `--stats` and `--timings`, for benchmarking with `get_time()` and `Timer` blocks
`add_version=True` | add `--version`, which displays `__version__`
`add_wizard=True` | add `-w`/`--wizard`, which asks the user for each argument value
`ext_logging=True` | add options to log to a file, use relative times or log to syslog
`multi_level_debug=True` | replace `-v`/`--verbose` with `-v`, `-vv`, `-vvv`
`report_func=function` | add report options and generate a report at the end of the execution

The **behavior tuning**:

**Argument** | **Default** | **Purpose**
--- | --- | ---
`action_at_interrupt` | `"exit"` | what to do on Ctrl+C: `"exit"`, `"continue"` or `"confirm"`
`autocomplete` | `False` | enable Bash completion with [`argcomplete`](shaping.md#automatic-bash-auto-completion-with-argcomplete)
`noargs_action` | `None` | [action to perform](utility.md#action-when-no-argument-given) when no argument is given (e.g. `"help"`, `"demo"`, `"wizard"`)
`post_actions` | `True` | whether post-actions (report, time statistics, `at_graceful_exit`) also run after an interrupt
`short_long_help` | `True` | `-h` shows the usage only and `--help` the full help; `False` makes both show the full help
`sudo` | `False` | re-run the script with `sudo` (or `runas` on Windows) when it lacks privileges

Each feature is described in [Utility features](utility.md) and [Tool shaping](shaping.md).

???+ example

    ```python
    initialize(add_demo=True,
               add_step=True,
               noargs_action="wizard",
               report_func=make_report)
    ```

An unknown keyword argument raises a `TypeError`.

-----

## Application logic

After `initialize(...)`, the global scope holds:

- `args`: the parsed arguments (an `argparse.Namespace`);
- `logger`: the configured logger, with the standard levels plus `success`, `failure`, `step`, `time`, `interact` and `detail` (see [internals](internals.md#pre-configured-colored-logger));
- `parser`: the real `ArgumentParser`, e.g. for calling `parser.error("...")`;
- the objects of the enabled features (`step`, `Step`, `get_time`, `Timer`, `progressbar`, `notify`, ...).

```python
if args.port < 1024 and not ts.is_admin():
    parser.error("a privileged port requires administrator rights")
logger.info(f"Connecting to {args.target}:{args.port}...")
logger.success("Done")
```

-----

## Exit handlers

Functions with the following names, defined in the script, are called automatically at the end of the execution:

**Handler** | **Called when**
--- | ---
`at_graceful_exit` | the execution ended normally (before `at_exit`)
`at_interrupt` | the user hit Ctrl+C (signal `SIGINT`), before `at_exit`
`at_terminate` | the process received `SIGTERM` (e.g. killed by another process or the OS), before `at_exit`
`at_exit` | always, at the very end, just before `logging.shutdown()`

```python
def at_graceful_exit():
    logger.success("All files processed")

def at_interrupt():
    logger.warning("Interrupted by the user")
```

See [customizable exit handlers](utility.md#customizable-exit-handlers) for the order of the post-actions and for disabling signals in a block of code with `DisableSignals`.

-----

## Reporting

The `Report` class and its elements describe a report that can be rendered to many formats (HTML, Markdown, PDF, JSON, CSV, XML, ...):

```python
from tinyscript.report import *

report = Report(
    Title("My title", tag="h2"),
    Section("My first section", tag="h4"),
    Code("#!/bin/bash\necho 'hello'", language="bash"),
    Section("My second section", tag="h4"),
    Text("A paragraph", size=11, color="blue"),
)
print(report.md())
print(report.html())
```

With `initialize(report_func=...)`, Tinyscript adds the report options (`--output`, `--title`, ...) and generates the report at the end of the execution. The function takes no argument and returns the report elements, in order:

```python
def make_report():
    return (
        Header(center="Nice report"),
        Footer(),
        Title("My nice report"),
        Section("A first section"),
        Text("Some introduction text"),
        Section("A second section"),
        Table(data, column_headers=headers),
        "This is a free text",
    )

if __name__ == '__main__':
    ...
    initialize(report_func=make_report)
```

When `report_func` is used, the report classes are also available in the global scope without importing `tinyscript.report`.

!!! note "Raw-text report parsing"

    `ts.report2objects` converts a [WPScan](https://github.com/wpscanteam/wpscan)-like text report into report elements. Without the report classes in scope, it returns a list of `(element_class, content)` tuples:

    ```pycon
    >>> from tinyscript.helpers import report2objects
    >>> with open("wpscan.txt") as f:
    ...     obj = report2objects(f.read())
    >>> obj
    [("Text", "..."), ...]
    ```

    With the report classes imported, it returns element instances:

    ```pycon
    >>> from tinyscript.helpers import report2objects
    >>> from tinyscript.report import *
    >>> with open("wpscan.txt") as f:
    ...     obj = report2objects(f.read())
    >>> obj
    [<Text: text-1>, ...]
    ```

See [Report generation](reporting.md) for the elements and output formats.
