# Tool Shaping

This page covers everything that shapes how a tool presents itself: its help message, banner, verbosity and logging options, and the organization of its arguments.

-----

## Metadata

Metadata is defined with *dunders* (double-underscore variables) at the top of the script. Tinyscript uses it to format the help message.

```python
from tinyscript import *

__script__       = "My Script"
__author__       = "John Doe"
__email__        = "john.doe@example.com"
__version__      = "1.0"
__status__       = "beta"
__contributors__ = [
    {'author': "James McAdams", 'email': "j.mcadams@example.com"},
    {'author': "h4x0r1234", 'reason': "for his kind testing"},
]
__credits__      = "Thanks to Bob for his contribution"
__copyright__    = ("John Doe Inc.", 2020, 2023)
__license__      = "agpl-3.0"
__reference__    = "..."
__source__       = "..."
__training__     = "..."
__doc__          = "This tool ..."
__examples__     = ["-v"]

initialize()
```

This gives the following help message:

```console hl_lines="2-12"
$ python tool.py --help
My Script 1.0 (beta)
Author      : John Doe (john.doe@example.com)
Contributors: James McAdams (j.mcadams@example.com)
              h4x0r1234 - for his kind testing
Copyright   : © 2020-2023 John Doe Inc.
Credits     : Thanks to Bob for his contribution
License     : GNU Affero General Public License v3.0
Reference   : ...
Source      : ...
Training    : ...

This tool ...

usage: python tool.py [-h] [--help] [-v]

extra arguments:
  -h               show usage message and exit
  --help           show this help message and exit
  -v, --verbose    verbose mode (default: False)

Usage example:
  python tool.py -v
```

The first line shows `__script__` (the script's filename when not set), `__version__` and `__status__`. The fields that follow are displayed in alphabetical order, and only when they are set.

[See example here](examples/metadata.md)

For the list of all metadata fields, see [Building a tool](usage.md#metadata) and the [reference](reference.md#metadata-fields).

-----

## Package requirements checking

The `__requires__` dunder declares the packages (and versions) the tool needs. They are checked when `initialize(...)` runs, before parsing the arguments:

```python hl_lines="2"
...
__requires__ = {'tinyscript': "1.23", 'requests': ">=2.32", 'numpy': "<2"}
...
    initialize(...)
...
```

A version without an operator means "at least this version". The supported operators are `<`, `<=`, `>`, `>=`, `==` and `!=`. If a requirement is not met, a `RequirementError` is raised:

```console
$ python tool.py
[...]
RequirementError: Bad version for module 'requests' ; should be <1.0 while actual version is 2.34.2
```

-----

## Help message styling

The help texts can be written in a markup language, so that the help is rendered with colors and styling in the terminal. The language is set with the `__docformat__` dunder; `None` (the default) means plain text. The rendering relies on [Rich](https://github.com/Textualize/rich).

The supported values are `"md"` (Markdown), `"html"`, `"rst"` (reStructuredText) and `"textile"`.

```python hl_lines="2"
...
__docformat__ = "md"
__doc__ = """
This tool **does** something with `code`.

- item one
- item two
"""
...
```

!!! warning "Formats other than Markdown"

    HTML, reStructuredText and Textile are first converted to Markdown with [`pypandoc`](https://pypi.org/project/pypandoc/), which needs [Pandoc](https://pandoc.org/) to be installed. With complex texts, the conversion can break the indentation or the layout. Writing the help directly in Markdown avoids the conversion.

The styles can be tuned with the `DOCFORMAT_THEME` constant, a dictionary mapping [Rich style names](https://rich.readthedocs.io/en/stable/style.html) (e.g. `markdown.h1`, `markdown.strong`, `markdown.code`) to the keyword arguments of [`rich.style.Style`](https://rich.readthedocs.io/en/stable/reference/style.html):

```python
DOCFORMAT_THEME = {
    'markdown.h1':     {'color': "blue", 'bold': True},
    'markdown.strong': {'color': "red", 'bold': True},
}
```

-----

## Script banner

A banner made of ASCII art can be displayed when the tool starts, in two ways:

- by passing `add_banner=True` to `initialize(...)`, in which case a random font is used:

    ```python hl_lines="2"
    initialize(...
               add_banner=True,
               ...)
    ```

- by defining the `BANNER_FONT` constant with a font name.

The banner text is the script's name without its extension, unless the `__banner__` dunder is set. It can also come from an argument: `BANNER_ARG` holds the destination name of the argument whose value is to be displayed.

The `BANNER_STYLE` constant styles the banner with the following properties:

- `adjust`: `left`, `center` or `right` (centered by default);
- `bgcolor`: the background color;
- `fgcolor`: the foreground color.

```python hl_lines="2 3"
...
BANNER_FONT = "standard"
BANNER_STYLE = {'adjust': "left", 'fgcolor': "blue"}
...
```

The banner relies on [`asciistuff`](https://github.com/dhondta/python-asciistuff), which is only imported when a banner is displayed.

-----

## Multi-level debugging

This is enabled by passing `multi_level_debug=True` to `initialize(...)`.

```python hl_lines="2"
initialize(...
           multi_level_debug=True,
           ...)
```

This replaces the `-v`/`--verbose` flag with a counter: `-v`, `-vv` or `-vvv`.

!!! note "Debug levels"

    **Option** | **Without `multi_level_debug`** | **With `multi_level_debug`**
    --- | --- | ---
    (none) | `logging.INFO` | `logging.ERROR`
    `-v` | `logging.DEBUG` | `logging.WARNING`
    `-vv` | | `logging.INFO`
    `-vvv` | | `logging.DEBUG`

[See example here](examples/multi-level-debug.md)

-----

## Extended logging options

This is enabled by passing `ext_logging=True` to `initialize(...)`.

```python hl_lines="2"
initialize(...
           ext_logging=True,
           ...)
```

This adds the following options:

- `-f`, `--logfile`: also saves the log messages to the given file;
- `-r`, `--relative`: displays the log timestamps relative to the start of the execution;
- `-s`, `--syslog`: also sends the log messages to `/var/log/syslog` (Linux only).

-----

## Log message format

The format of the log messages is set by two constants, applied by `initialize(...)`:

**Constant** | **Default**
--- | ---
`LOG_FORMAT` | `"%(asctime)s [%(levelname)s] %(message)s"`
`DATE_FORMAT` | `"%H:%M:%S"`
`TIME_MILLISECONDS` | `False` (set to `True` to append milliseconds to the time)

```python
LOG_FORMAT  = "%(asctime)s %(levelname)-8s %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
```

See the [`logging` documentation](https://docs.python.org/3/library/logging.html#logrecord-attributes) for the available attributes.

-----

## Multi-level help

This is enabled by setting the `__details__` dunder: a list of extra help texts.

```python hl_lines="2 3 4 5"
...
__details__ = [
    """Extra documentation, displayed with -hh.""",
    """Other extra documentation, displayed with -hhh.""",
]
...
initialize(...)
...
```

This replaces the help options with a counter: `-h`, `-hh` or `-hhh`.

!!! note "Help levels"

    - `-h`: the full help message;
    - `-hh`: the full help message and the first string of `__details__`;
    - `-hhh`: the full help message and the first two strings of `__details__`.

    Strings beyond the first two are ignored on purpose. When `__details__` is set, there is no `--help` option and [short/long help](#shortlong-help) does not apply.

[See example here](examples/multi-level-help.md)

-----

## Short/Long help

This is controlled by the `short_long_help` parameter of `initialize(...)`, which is `True` by default.

```python hl_lines="2"
initialize(...
           short_long_help=False,
           ...)
```

When `True`, `-h` only displays the usage line and `--help` shows the full help message. When `False`, `-h` and `--help` both display the full help message.

-----

## Argument notes

The `note` keyword argument of `add_argument` adds a line starting with `NB:` under the help of the argument:

```python
parser.add_argument("-r", "--read-config", help="read args from a config file", note="command-line arguments take precedence")
```

```console
  -r INI, --read-config INI
                        read args from a config file (default: None)
                         NB: command-line arguments take precedence
```

-----

## Argument groups ordering

Groups can be ordered with the `after` and `before` keyword arguments of `add_argument_group`. Calling `add_argument_group` with the title of an existing group returns that group.

```python hl_lines="2"
...
parser.add_argument_group("custom arguments", before="extra arguments")
...
```

-----

## Subparser choices sorted per category

When defining subparsers, the `category` keyword argument of `add_parser` sorts the commands into categories. With many commands, this makes the help message easier to read.

```python hl_lines="3 4"
...
cmds = parser.add_subparsers(dest="command", metavar="CMD", title="positional argument", description="command to be executed")
cmd1 = cmds.add_parser("command1", category="category1", help="this does something")
cmd2 = cmds.add_parser("command2", category="category2", help="this does something")
initialize()
...
```

This example yields a help message that proposes `CMD`, the *command to be executed*, with *category1* holding *command1* and *category2* holding *command2*.

!!! tip "Limiting the examples per command"

    With many subcommands, the examples list can become long. Setting `__example_limit__` to a non-zero integer keeps only one random example per command. As a dictionary, it enables this per parser, keyed by the parser name (`main` for the main parser) or the subparsers' destination (e.g. `{'main': 1}`).

-----

## Automatic Bash auto-completion with `argcomplete`

With `autocomplete=True`, `initialize(...)` applies [`argcomplete.autocomplete`](https://github.com/kislyuk/argcomplete) to the parser. The script and the shell still need to be set up as described in [`argcomplete`'s README](https://github.com/kislyuk/argcomplete).

In Bash:

```console
$ activate-global-python-argcomplete --user
```

Your script, let us say `test.py`:

```python hl_lines="2 5"
#!/usr/bin/python3
# PYTHON_ARGCOMPLETE_OK
...
parser.add_argument("test", choices=["a", "b", "c"])
initialize(autocomplete=True)
...
```

!!! note "`PATH`"

    `test.py` needs to be in a folder listed in the `PATH` environment variable.

In Bash:

```console
$ eval "$(register-python-argcomplete test.py)"
```

Besides `choices`, the values to be proposed can be computed with the `completer` keyword-argument of `add_argument`, a function that takes keyword-arguments (e.g. `prefix`, `parsed_args`) and returns a list of strings:

```python
parser.add_argument("name", completer=lambda **kwargs: ["alice", "bob"])
```
