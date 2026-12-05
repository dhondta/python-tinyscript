# Tinyscript Internals

## Proxy parser

This is a parser that collects calls to a common `argparse.ArgumentParser` so that, inside the tiny script/tool, a few lines of code can be spared by not redefining the `argparse.ArgumentParser` with its (long) parameters (e.g. the epilog).

Normal script :

```python hl_lines="3 5"
...
if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog=..., epilog=..., ...)
    parser.add_argument(...)
    args = parser.parse_args()
    ...
```

With Tinyscript :

```python hl_lines="5"
from tinyscript import *
...
if __name__ == '__main__':
    parser.add_argument(...)
    initialize()  # also does many other things than just parsing !
    ...
```

-----

## Pre-defined help formatting

While sparing lines of code due to not redefining a complete argument parser, Tinyscript uses a pre-defined help formatting based on metadata, making very easy to build a well-formatted script/tool in only a few lines of code.

Here is an example of help output, for a tool with an author, an email address, a version, a description and an example:

```console
$ python tool.py --help
tool.py 1.0
Author: John Doe (john.doe@example.com)

This tool ...

usage: python tool.py [-h] [--help] [-v]

extra arguments:
  -h               show usage message and exit
  --help           show this help message and exit
  -v, --verbose    verbose mode (default: False)

Usage example:
  python tool.py ...
```

The metadata and the description come first, then the usage line, the arguments grouped by section (the tool's own arguments, then `extra arguments` and the groups of the enabled features), and the examples.

!!! note "Short/long help"
    
    The default behavior of help options is that "`-h`" only gives usage information while "`--help`" provides the full help message. This can be disabled using a parameter, see [this section of the documentation](shaping.md#shortlong-help).

-----

## Customizable initialization

`initialize(...)` is the single entry point of the features. When called, it:

1. finds the tool's global scope by walking up the call stack, so that it can read the metadata and constants and inject `args`, `parser`, `logger` and the feature objects;
2. checks the `__requires__` packages;
3. builds the real parser by replaying the calls recorded by the proxy parser, then adds the options of the enabled features;
4. parses the command line (or performs the `noargs_action` when there is no argument);
5. restarts the script with `sudo` if requested and needed;
6. configures the logger, the features and the hotkeys, and displays the banner;
7. registers an `atexit` handler for the [exit handlers and post-actions](utility.md#customizable-exit-handlers).

Its parameters are listed in the [reference](reference.md#initialize) and explained in [Tool shaping](shaping.md) and [Utility features](utility.md).

-----

## Pre-configured colored logger

Tinyscript preconfigures a logger using the [`logging`](https://docs.python.org/3/howto/logging-cookbook.html) and [`coloredlogs`](https://github.com/xolox/python-coloredlogs) modules, immediately accessible in the global scope when `initialize` has been executed. If required, the logging format can be redefined.

Normal script :

```python hl_lines="3 4"
import logging

logging.basicConfig(...)
logger = logging.getLogger(...)
...
```

With Tinyscript :

```python hl_lines="3 4 8"
from tinyscript import *  # from this point, a logger is already setup
...
LOG_FORMAT  = "..."  # new format can be defined
DATE_FORMAT = "..."  # new format can be defined
...
if __name__ == '__main__':
    ...
    initialize()  # the logger is then reconfigured with the new formats
```

Besides the standard levels, the logger has custom levels, each with its own color:

**Level** | **Value** | **Method**
--- | --- | ---
`DETAIL` | 5 | `logger.detail(...)`, below `DEBUG`
`INTERACT` | 100 | `logger.interact(...)`, used by the interaction feature
`STEP` | 101 | `logger.step(...)`, used by the stepping feature
`TIME` | 102 | `logger.time(...)`, used by the timing feature
`SUCCESS` | 103 | `logger.success(...)`
`FAILURE` | 104 | `logger.failure(...)`

Their values are above `CRITICAL` (except `DETAIL`), so they are always displayed. More levels can be added with `logging.addLogLevel` (see [`logging` enhancements](enhancements.md#logging)). The format is described in [Tool shaping](shaping.md#log-message-format).

-----

## Advanced option clash resolution

The arguments defined by the tool are added to the parser before the options of the features (`-h`, `--help`, `-v`, `--step`, ...), so they always take precedence. Each feature's option is then added with `argparse`'s conflict detection:

1. first with all its option strings (e.g. `-v` and `--verbose`);
2. on a clash, without the short option string (`--verbose`);
3. if the long option string clashes too, with a prefix or a suffix (e.g. `--verbose-mode`), when the option has one; otherwise, the option is dropped.

The renamed options are recorded, so that the features still find their values in `args`. The [reference](reference.md#extra-options) gives the renaming of every option.

-----

## Pre-imports

Common standard and popular modules are preimported by the star import, and some of them are enhanced with additional features. The `__imports__` dunder lists them:

```pycon
>>> from tinyscript import *
>>> pprint(__imports__)
{'bad': [],
 'enhanced': {'code': 'codep',
              'functools': 'ftools',
              'getpass': 'pswd',
              'hashlib': 'hash',
              'inspect': 'inspectp',
              'itertools': 'itools',
              'json': 'jsonp',
              'logging': 'log',
              'random': 'rand',
              're': 'regex',
              'string': 'stringp',
              'virtualenv': 'venv'},
 'optional': ['bs4', 'fs', 'loremipsum', 'requests'],
 'standard': ['argparse', 'ast', 'base64', 'binascii', 'codext', 'collections', 'colorful', 'configparser',
              'ctypes', 'fileinput', 'os', 'platform', 'shlex', 'shutil', 'signal', 'string', 'struct',
              'subprocess', 'sys', 'time', 'types', 'uuid']}
```

- `standard`: modules imported in the global namespace by `from tinyscript import *`;
- `enhanced`: native modules extended with additional functions (the values are the names of Tinyscript's extension modules), described in [Enhanced modules](enhancements.md);
- `optional`: modules imported only if they are installed;
- `bad`: modules that failed to load.

Most modules are loaded **lazily**: they are only really imported when first used, which keeps the star import fast.

Other modules can be loaded with `load(module, tsmodule=None, optional=False, lazy=True)`: it imports `module` into the global namespace (lazily by default). If it cannot be imported and `optional` is `False`, its name is appended to `__imports__['bad']`. `reload` (from `importlib`) and `import_module` are also available.

-----

## Virtual environment context

It is possible to manage a virtual environment from within the script using the `virtualenv` module or the `VirtualEnv` context manager. Each available function from the module can be accessed from a context manager instance.

```python hl_lines="2 4 6"
...
with VirtualEnv("venv", "requirements.txt") as venv:
    ...
    for package, version in venv.list_packages():
        ...
    venv.install("my-package")
    ...
```
