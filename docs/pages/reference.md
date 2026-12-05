# Reference

This page gathers, in one place, everything a tool can set to tune Tinyscript: the parameters of `initialize(...)`, the metadata fields, the constants, and the options added by the features.

-----

## `initialize(...)`

```python
initialize(add_banner=False, add_config=False, add_demo=False, add_interact=False, add_notify=False,
           add_progress=False, add_step=False, add_time=False, add_version=False, add_wizard=False,
           sudo=False, multi_level_debug=False, short_long_help=True, action_at_interrupt="exit",
           ext_logging=False, noargs_action=None, post_actions=True, report_func=None, autocomplete=False)
```

**Parameter** | **Default** | **Effect** | **Details**
--- | --- | --- | ---
`add_banner` | `False` | display an ASCII art banner (random font) at startup | [banner](shaping.md#script-banner)
`add_config` | `False` | add `-r`/`--read-config` and `-w`/`--write-config` | [INI file](utility.md#using-a-configuration-ini-file)
`add_demo` | `False` | add `--demo` (needs `__examples__`) | [demo](utility.md#playing-a-demo)
`add_interact` | `False` | add `--interact`, `--host` and `--port` | [interaction](utility.md#interacting-during-the-execution)
`add_notify` | `False` | add `-n`/`--notify` (also enabled by any `NOTIFICATION_*` constant) | [notifications](utility.md#displaying-notifications)
`add_progress` | `False` | add `-p`/`--progress` | [progress](utility.md#displaying-progress)
`add_step` | `False` | add `--step` | [stepping](utility.md#stepping-the-execution)
`add_time` | `False` | add `--stats` and `--timings` | [timing](utility.md#timing-the-execution)
`add_version` | `False` | add `--version` (needs `__version__`) | [version](utility.md#adding-the-version-option)
`add_wizard` | `False` | add `-w`/`--wizard` | [wizard](utility.md#starting-a-wizard)
`sudo` | `False` | restart with `sudo -E` (`runas` on Windows) without administrator privileges | [privileges](utility.md#privilege-elevation)
`multi_level_debug` | `False` | replace `-v`/`--verbose` with `-v` to `-vvv` | [debugging](shaping.md#multi-level-debugging)
`short_long_help` | `True` | `-h` shows the usage line, `--help` the full help | [help](shaping.md#shortlong-help)
`action_at_interrupt` | `"exit"` | action on Ctrl+C: `"exit"`, `"continue"` or `"confirm"` | [interrupt](utility.md#customizable-exit-handlers)
`ext_logging` | `False` | add `-f`/`--logfile`, `-r`/`--relative` and `-s`/`--syslog` (Linux) | [logging](shaping.md#extended-logging-options)
`noargs_action` | `None` | action when no argument is given | [no argument](utility.md#action-when-no-argument-given)
`post_actions` | `True` | run the post-actions (report, statistics, `at_graceful_exit`) after an interrupt too | [exit](utility.md#customizable-exit-handlers)
`report_func` | `None` | function returning report elements; adds the report options | [reporting](utility.md#easy-reporting)
`autocomplete` | `False` | apply `argcomplete.autocomplete` to the parser | [completion](shaping.md#automatic-bash-auto-completion-with-argcomplete)

Any other keyword argument raises a `TypeError`.

-----

## Metadata fields

These dunders are read from the tool's global scope.

**Field** | **Type** | **Purpose**
--- | --- | ---
`__author__` | `str` | author's name, in the help
`__banner__` | `str` | text of the [banner](shaping.md#script-banner) and name of the [notifications](utility.md#displaying-notifications) (defaults to the script name without extension)
`__contributors__` | `list` of `dict` | contributors, each with the keys `author`, `email` and `reason` (all optional)
`__copyright__` | `str` or `tuple` | copyright text, or `(text, start_year[, end_year])`
`__credits__` | `str` | credits text
`__details__` | `list` of `str` | extra help texts for [multi-level help](shaping.md#multi-level-help) (`-hh`, `-hhh`)
`__doc__` | `str` | description of the tool, displayed after the metadata
`__docformat__` | `str` | [markup language](shaping.md#help-message-styling) of the help: `None`, `"md"`, `"html"`, `"rst"` or `"textile"`
`__email__` | `str` | author's email address, displayed next to the name
`__example_limit__` | `int` or `dict` | keep one random example per command in the help (see [subparsers](shaping.md#subparser-choices-sorted-per-category))
`__examples__` | `list` of `str` | example arguments, displayed in the help and used by `--demo`
`__license__` | `str` | license short name (see `ts.list_licenses()`), expanded in the help
`__reference__` | `str` | free text, e.g. a book or a course
`__requires__` | `dict` | [package requirements](shaping.md#package-requirements-checking), e.g. `{'requests': ">=2.32"}`
`__script__` | `str` | name at the top of the help (defaults to the script's filename)
`__source__` | `str` | free text, e.g. where the tool comes from
`__status__` | `str` | status displayed in parentheses after the version, e.g. `"beta"`
`__training__` | `str` | free text, e.g. a training the tool comes from
`__version__` | `str` | version, after the tool name and for `--version`

The help displays `__script__`, `__version__` and `__status__` on its first line, then `__author__` (with `__email__`), `__contributors__`, `__copyright__`, `__credits__`, `__license__`, `__reference__`, `__source__` and `__training__` when they are set, then `__doc__`.

-----

## Constants

These constants are read from the tool's global scope when `initialize(...)` runs.

**Constant** | **Default** | **Purpose**
--- | --- | ---
`LOG_FORMAT` | `"%(asctime)s [%(levelname)s] %(message)s"` | [log message format](shaping.md#log-message-format)
`DATE_FORMAT` | `"%H:%M:%S"` | log time format
`TIME_MILLISECONDS` | `False` | include milliseconds in the log time
`BANNER_FONT` | `None` | font of the [banner](shaping.md#script-banner); setting it displays the banner
`BANNER_STYLE` | `{}` | banner style: `adjust`, `bgcolor`, `fgcolor`
`BANNER_ARG` | `None` | destination of the argument whose value is the banner text
`DOCFORMAT_THEME` | `{}` | Rich styles for the [styled help](shaping.md#help-message-styling)
`HOTKEYS` | `None` | [hotkeys](utility.md#hot-keys): `"default"`, a dictionary, or both in a tuple
`NOTIFICATION_ICONS_PATH` | Tinyscript's icons | folder of the [notification](utility.md#displaying-notifications) icons
`NOTIFICATION_LEVEL` | `logging.SUCCESS` | minimum level of the notified log messages
`NOTIFICATION_TIMEOUT` | `5` | display time of a notification, in seconds

The [helpers](helpers.md#useful-constants-and-compatibility-functions) page lists the read-only constants provided by Tinyscript (`LINUX`, `WINDOWS`, `ADMIN`, `TTY`, ...).

-----

## Global objects

After the star import:

**Name** | **Description**
--- | ---
`parser` | the proxy parser, replaced by the real `ArgumentParser` after `initialize(...)`
`logger` | the main logger
`ts` | the namespace holding the [helpers](helpers.md)
`initialize` | the initialization function
`DisableSignals` | context manager ignoring signals in a block
`VirtualEnv`, `PipPackage` | [virtual environment](internals.md#virtual-environment-context) helpers
`load`, `reload`, `import_module` | [module loading](internals.md#pre-imports) functions
`__imports__` | the preimported modules
the preimported modules | `argparse`, `os`, `re`, `sys`, `json`, `logging`, ... (see [pre-imports](internals.md#pre-imports))

After `initialize(...)`:

**Name** | **Feature** | **Description**
--- | --- | ---
`args` | always | the parsed arguments
`step`, `Step` | `add_step` | [stepping](utility.md#stepping-the-execution) function and context manager
`get_time`, `get_time_since_last`, `Timer`, `time_manager` | `add_time` | [timing](utility.md#timing-the-execution) functions, context manager and manager
`progressbar`, `progress_manager` | `add_progress` | [progress bar](utility.md#displaying-progress) function and manager
`notify` | always | [desktop notification](utility.md#displaying-notifications) function
`interact`, `InteractiveConsole`, `RemoteInteractiveConsole`, `compile_command` | always | [interaction](utility.md#interacting-during-the-execution) helpers (inactive without `--interact`)
`Report`, `Title`, `Table`, ... | `report_func` | [report classes](reporting.md)

The helpers of a disabled feature are still defined but do nothing, so a tool can call them unconditionally.

-----

## Extra options

These are the options added by the features, in the order they are added to the parser.

**Group** | **Option** | **Feature** | **Renamed to on a clash**
--- | --- | --- | ---
config | `-r`, `--read-config` | `add_config` | (dropped)
config | `-w`, `--write-config` | `add_config` | (dropped)
extra | `--demo` | `add_demo` | `--play-demo`
extra | `-h` / `--help` | always | (dropped)
interaction | `--interact` | `add_interact` | `--interact-mode`
interaction | `--host` | `add_interact` | `--remote-host`
interaction | `--port` | `add_interact` | `--remote-port`
extra | `-n`, `--notify` | `add_notify` | `--notify-mode`
extra | `-p`, `--progress` | `add_progress` | `--progress-mode`
extra | `--step` | `add_step` | `--step-mode`
timing | `--stats` | `add_time` | `--time-stats`
timing | `--timings` | `add_time` | `--timings-mode`
extra | `--version` | `add_version` | `--show-version`
extra | `-v`, `--verbose` | always | `--verbose-mode`
extra | `-v` (counter) | `multi_level_debug` | (dropped)
extra | `-w`, `--wizard` | `add_wizard` | `--start-wizard`
report | `--output` | `report_func` | `--report-output`
report | `--title` | `report_func` | `--report-title`
report | `--css` | `report_func` | `--report-css`
report | `--theme` | `report_func` | `--report-theme`
report | `--filename` | `report_func` | `--report-filename`
extra | `-f`, `--logfile` | `ext_logging` | (dropped)
extra | `-r`, `--relative` | `ext_logging` | `--relative-time`
extra | `-s`, `--syslog` | `ext_logging` | `--syslog-mode`

## Option name clashes

The tool's own arguments are added first, so they always win. When a feature's option clashes with an existing one, Tinyscript:

1. retries without the short option (e.g. `-v, --verbose` becomes `--verbose` if `-v` is taken);
2. if the long option clashes too, renames it with the prefix or suffix of the last column (e.g. `--verbose-mode`);
3. drops the option if it has no prefix or suffix.

For example, a tool that defines `--help`, `-v`/`--version` and `--step` gets `--show-version`, `--verbose` (without `-v`) and `--step-mode`, and no `--help` option:

```console
$ python clash.py -h
usage: python clash.py [--help HELP] [-v VERSION] [--step STEP] [-h]
                       [--step-mode] [--show-version] [--verbose]
```

Tinyscript itself keeps track of the renamed options, so its features keep working.
