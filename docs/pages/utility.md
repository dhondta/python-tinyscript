# Utility Features

Each feature on this page is enabled with a keyword argument of `initialize(...)`. Most of them add command-line options to the tool and put helper objects (functions, context managers) in its global scope. When a feature is disabled, these helpers are still defined but do nothing, so that the code does not need to check whether the feature is on.

-----

## Privilege elevation

This is enabled by passing `sudo=True` to `initialize(...)`.

```python hl_lines="2"
initialize(...
           sudo=True,
           ...)
```

If the script does not run with administrator privileges, it is restarted with `sudo -E` (or `runas` on Windows), which prompts the user for credentials.

[See example here](examples/sudo.md)

-----

## Playing a demo

This is enabled by passing `add_demo=True` to `initialize(...)`, and requires `__examples__` to be a non-empty list.

```python hl_lines="2 5"
...
__examples__ = ["test", "-sv", "-d --test"]
...
initialize(...
           add_demo=True,
           ...)
...
```

This adds the `--demo` option, which runs the tool with a random example from `__examples__`.

[See example here](examples/demo.md)

-----

## Stepping the execution

This is enabled by passing `add_step=True` to `initialize(...)`.

```python hl_lines="2"
initialize(...
           add_step=True,
           ...)
```

This adds the `--step` option. When it is used, the execution pauses at each `step()` call and at each `Step(...)` block, and waits for the user to press a key:

```python hl_lines="4 5 8 10"
...
def my_function(...):
    # do something
    step("about to do something else")
    with Step("next block", at_end=True):
        # with at_end=True, the pause happens after the block instead of before
...
with Step("this is a first step"):
    # do something
with Step("this is a second step"):
    # do something else
...
```

This is useful to demonstrate a tool, or when the execution is split into steps that the user must trigger.

[See example here](examples/step.md)

-----

## Timing the execution

This is enabled by passing `add_time=True` to `initialize(...)`. Time is then measured where `get_time()`, `get_time_since_last()` or a `Timer(...)` block are used.

```python hl_lines="4 6 11 14 16"
...
def my_function(...):
    # do something
    get_time()
    # do something else
    with Timer(timeout=10):
        # this measures the time taken by this block
        # and stops its execution after 10 seconds
...
initialize(...
           add_time=True,
           ...)
...
with Timer("First block with time measure"):
    # do something
with Timer("Second block with time measure"):
    # do something else
...
```

This adds two options:

- `--stats`: displays the timing statistics at the end of the execution;
- `--timings`: displays the timing information where a timing function or block is used.

!!! note "Timing functions"

    - `get_time(message=None, start=None)`: displays the time elapsed since the start of the execution, or since `start` (a timestamp) when given. `message` replaces the default message.
    - `get_time_since_last(message=None)`: displays the time elapsed since the last measure (from `Timer`, `get_time` or `get_time_since_last`).
    - `Timer(description=None, message=..., timeout=None, fail_on_timeout=False, precision=True)`: a block whose execution time is measured. `description` is displayed at the beginning of the block with `--timings`. `timeout` (in seconds) stops the block when it runs too long: the execution then continues after the block, unless `fail_on_timeout=True`, in which case a `TimeoutError` with `message` is raised. With `precision=True`, a precise measure (`time.perf_counter`) is displayed as well.

!!! warning "Timeouts on Windows"

    The `timeout` parameter relies on `signal.SIGALRM`, which does not exist on Windows. There, a warning is logged and the timeout is ignored.

[See example here](examples/timing.md)

-----

## Displaying progress

This is enabled by passing `add_progress=True` to `initialize(...)`. It relies on [`tqdm`](https://github.com/tqdm/tqdm).

```python hl_lines="2 5"
initialize(...
           add_progress=True,
           ...)
...
for i in progressbar(10):
    # do something
...
```

This adds the `-p`/`--progress` option. Without it, the progress bars are not displayed: `progressbar(...)` returns the iterable itself (or a `range`), and the methods of `progress_manager` (`update`, ...) do nothing, so the same code works with and without the option.

The global scope gets:

- `progressbar(...)`: with an integer (or `range`-like arguments), it works like `tqdm.trange`; with an iterable, like `tqdm.tqdm`. Keyword arguments are passed to `tqdm`.
- `progress_manager`: the object behind `progressbar`, with `start(...)` (opens a `tqdm` bar), `range(...)` (opens a `tqdm.trange` bar) and `stop()` (closes the current bar). The other attributes are forwarded to the current `tqdm` bar (e.g. `progress_manager.update(1)`). The bar still open at exit is closed automatically.

-----

## Displaying notifications

This can be enabled in two ways:

- by passing `add_notify=True` to `initialize(...)`:

    ```python hl_lines="2"
    initialize(...
               add_notify=True,
               ...)
    ```

- by defining any of the notification constants.

**Constant** | **Default** | **Description**
--- | --- | ---
`NOTIFICATION_ICONS_PATH` | Tinyscript's folder of icons | folder holding the icons, named after the level in lowercase (e.g. `success.png`)
`NOTIFICATION_LEVEL` | `logging.SUCCESS` | minimum log level of the messages to be notified
`NOTIFICATION_TIMEOUT` | `5` | display time of a notification, in seconds

This adds the `-n`/`--notify` option. When it is used, every log message at or above `NOTIFICATION_LEVEL` is also displayed as a desktop notification, titled with the tool's name (`__banner__` or `__script__`).

The icons are PNG files. On Windows, they are converted to the ICO format, the only one supported there, and the texts that are too long are shortened (63 characters for the title and 255 for the message).

The `notify` function, a wrapper around [`plyer`](https://github.com/kivy/plyer)'s `notification.notify`, is also put in the global scope. Calling it directly works regardless of the `-n`/`--notify` option.

-----

## Interacting during the execution

This is enabled by passing `add_interact=True` to `initialize(...)`. It opens a Python console during the execution, with the tool's global scope, relying on the built-in [`code`](https://docs.python.org/3/library/code.html) module.

```python hl_lines="2"
initialize(...
           add_interact=True,
           ...)
...
interact("Inspect the variables here ; hit Ctrl+D to continue")
...
```

This adds the following options:

- `--interact`: enables the interaction mode;
- `--host`: the remote host to interact with (defaults to `127.0.0.1`);
- `--port`: the remote port to interact with (defaults to `12345`).

The global scope gets:

- `interact(banner=None, readfunc=None, namespace=None, exitmsg=None)`: opens a console (see [`code.interact`](https://docs.python.org/3/library/code.html#code.interact));
- `InteractiveConsole(banner=None, namespace=None, filename='<console>', exitmsg=None)`: a context manager version, whose `interact()` method opens the console;
- `RemoteInteractiveConsole(...)`: the same, but the console is served over a socket to `--host`:`--port`;
- `compile_command`: [`code.compile_command`](https://docs.python.org/3/library/code.html#code.compile_command).

Without `--interact`, these do nothing.

-----

## Starting a wizard

This is enabled by passing `add_wizard=True` to `initialize(...)`. It asks the user for the value of each argument, interactively.

```python hl_lines="2"
initialize(...
           add_wizard=True,
           ...)
```

This adds the `-w`/`--wizard` option.

-----

## Using a configuration INI file

This is enabled by passing `add_config=True` to `initialize(...)`. It reads or writes the arguments of the tool from/to an INI file. This is handy for passing a complex set of arguments to a colleague, or for remembering how a tool was run.

```python hl_lines="2"
initialize(...
           add_config=True,
           ...)
```

This adds two options:

- `-r`, `--read-config`: the INI file to read the arguments from (the arguments given on the command line take precedence);
- `-w`, `--write-config`: the INI file to write the arguments of the current execution to, at the end of the execution.

The arguments of the main parser are in the `[main]` section, with the chosen subcommand, if any. The arguments of a subcommand are in a section named after it. For example, `tool.py --x b -w tool.ini run --foo bar fast -n 3` writes:

```ini
[main]
x = b
cmd = run

[run]
foo = bar
mode = fast

[fast]
n = 3
```

When a required argument is missing from the file, its value is asked for. An optional subcommand that is missing from the file is not used.

!!! note "As a `noargs_action`"

    With `noargs_action="config"`, running the tool without arguments reads `config.ini`.

!!! note "Option name clashes"

    `-r` and `-w` are also used by `ext_logging` (`-r`/`--relative`) and `add_wizard` (`-w`/`--wizard`). When these features are combined, the short options go to the configuration options, and the others keep their long form only (`--relative`, `--wizard`).

-----

## Adding the version option

This is enabled by passing `add_version=True` to `initialize(...)`.

```python hl_lines="2"
initialize(...
           add_version=True,
           ...)
```

This adds the `--version` option, which displays `__version__`. The option is only added when `__version__` is defined.

-----

## Action when no argument given

This is set by passing `noargs_action="[action]"` to `initialize(...)`. When the tool runs without any argument, the given action is triggered instead of the default `argparse` behavior (an error saying that arguments are missing). The related feature is enabled automatically.

```python hl_lines="2"
initialize(...
           noargs_action="help",
           ...)
```

!!! note "Available actions"

    - [`config`](#using-a-configuration-ini-file): read the arguments from `config.ini`
    - [`demo`](#playing-a-demo): run a random example
    - [`help`](shaping.md#shortlong-help): display the full help
    - [`interact`](#interacting-during-the-execution): enable the interaction mode
    - [`notify`](#displaying-notifications): enable notifications
    - [`progress`](#displaying-progress): enable progress bars
    - [`step`](#stepping-the-execution): enable the stepping mode
    - [`time`](#timing-the-execution): display time statistics at exit
    - [`usage`](shaping.md#shortlong-help): display the usage line
    - [`version`](#adding-the-version-option): display the version
    - [`wizard`](#starting-a-wizard): start the wizard

    Any other value raises a `ValueError`.

-----

## Easy reporting

This is enabled by passing `report_func=[function]` to `initialize(...)`. The function takes no argument and returns the report elements, in order. Tinyscript calls it at the end of the execution and renders the report in the format chosen by the user.

```python hl_lines="2 6 7 8 14"
...
def make_report():
    # define a list of headers here
    # process a list of data rows
    return (
        Header("", "Center heading line", ""),
        Footer(),  # prints the page number at the center of the footer
        Title("Report title"),
        Table(rows, column_headers=headers),
    )
...
    ...
    initialize(...
               report_func=make_report,
               ...)
    ...
```

The report classes (`Report`, `Title`, `Table`, ...) are put in the global scope, so there is no need to import `tinyscript.report`.

This adds the following options:

- `--output`: the report format, among `csv`, `html`, `json`, `md`, `pdf`, `rst`, `xml` and `yaml` (defaults to `pdf`, or to `html` if [WeasyPrint or Pango](installation.md#system-dependencies) is not available; see [output formats](reporting.md#output-formats));
- `--title`: the report title;
- `--css`: a custom stylesheet;
- `--theme`: the stylesheet theme (overridden by `--css`);
- `--filename`: the report filename.

The report is generated when the execution ends normally, or after an interrupt if `post_actions=True` (the default). It is written to `FILENAME.FORMAT` (`report.pdf` by default). An existing PDF file is overwritten; for the other formats, `-2`, `-3`, ... is appended to the name instead.

For more information, see [Report generation](reporting.md).

-----

## Customizable exit handlers

Functions with specific names, defined in the script, are called at the end of the execution:

- *exit*: at the very end, in any case:

    ```python
    def at_exit():
        # do something at the very end of the script/tool
    ```

- *graceful exit*: before *exit*, if the execution ended normally:

    ```python
    def at_graceful_exit():
        # do something before at_exit() if execution succeeded
    ```

- *interrupt*: before *exit*, if the user interrupted the execution (Ctrl+C, `SIGINT`):

    ```python
    def at_interrupt():
        # do something before at_exit() if the user interrupted execution
    ```

- *terminate*: before *exit*, if the process was terminated (`SIGTERM`), e.g. by another process or the OS:

    ```python
    def at_terminate():
        # do something before at_exit() if the process was terminated
    ```

At exit, Tinyscript runs the following, in order:

1. it writes the configuration file, if `--write-config` was used;
2. it closes the current progress bar, if any;
3. it calls `at_interrupt` or `at_terminate`, depending on how the execution ended;
4. it runs the post-actions (report generation, time statistics, then `at_graceful_exit`), except after a termination, and after an interrupt when `post_actions=False`;
5. it calls `at_exit`, then shuts down the logging.

!!! note "Action at interrupt"

    By default, Ctrl+C stops the script. This is changed with the `action_at_interrupt` parameter of `initialize(...)`:

    - `confirm`: ask the user whether the script should exit;
    - `continue`: ignore the interrupt and continue the execution;
    - `exit`: exit (the default).

!!! tip "Pausing the execution"

    On Linux and macOS, sending `SIGUSR1` to the process (`kill -USR1 <pid>`) pauses the execution.

The signals can be ignored in a block of code with the `DisableSignals` context manager, given the signal identifiers:

```python hl_lines="2"
...
with DisableSignals(SIGINT, SIGTERM) as _:
    # do something
    # interrupt and termination signals are ignored
    #  as long as we are in this block of code
...
```

-----

## Hot keys

Hotkeys can be defined to interact with the tool during its execution, by declaring the `HOTKEYS` constant. This feature relies on [`pynput`](https://github.com/moses-palmer/pynput) (rather than [`keyboard`](https://github.com/boppreh/keyboard), which only works with root privileges).

The `HOTKEYS` constant accepts several formats:

- `None` (the default): no hotkey;
- `"default"`: the default hotkeys (see below);
- a dictionary of user-defined hotkeys;
- a 2-tuple with `"default"` and a dictionary of user-defined hotkeys; the order matters, as the last element takes precedence.

The default hotkeys are:

**Key** | **Action**
--- | ---
`i` | interrupt the execution (`SIGINT`), after confirmation
`l` | display the last log record again
`q` | quit (`SIGTERM`), after confirmation

In a hotkey dictionary:

- the keys are key combinations (e.g. `"a"`, `"ctrl+e"`, ...);
- the values are either a callback function or a string, in which case the callback displays this string.

Each value can also be a 2-tuple with a string and the output function to use (by default `print`; e.g. `logger.info`). A callback function can return such a 2-tuple to the same effect.

```python
HOTKEYS = ("default", {
    'p': ("Processing...", logger.info),
    's': lambda: ("Saved", logger.success),
})
```

[See example here](examples/hotkeys.md)
