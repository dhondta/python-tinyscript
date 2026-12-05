# Quick start

This page builds a small but complete tool, `hasher.py`, which computes the hash of one or more files. It takes about five minutes and covers the essentials: the template, metadata, arguments, initialization, logging and a couple of features.

![Creating a script from the template](demos/create.svg)

-----

## 1. Create the script from the template

```sh
tsm new hasher
```

This writes `hasher.py` in the current folder:

```python
#!/usr/bin/python3
# -*- coding: UTF-8 -*-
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

The `TODO` comments mark the places to adapt.

-----

## 2. Fill in the metadata

The *dunders* (double-underscore variables) at the top describe the tool. Tinyscript uses them to build the help message, so there is no need to pass a description or an epilog to a parser:

```python
__author__    = "John Doe"
__email__     = "john.doe@example.com"
__version__   = "1.0"
__copyright__ = ("J. Doe", 2025)      # text and starting year
__license__   = "agpl-3.0"            # short name, expanded in the help
__doc__       = """
This tool computes the hash of one or more files.
"""
__examples__  = ["hasher.py", "-a md5 hasher.py README.md"]
```

Each item of `__examples__` holds the arguments only: the tool name is prepended automatically.

-----

## 3. Declare the arguments

`parser` comes from the star import. It accepts the usual [`add_argument`](https://docs.python.org/3/library/argparse.html#the-add-argument-method) calls, and Tinyscript provides [ready-made argument types](helpers.md#common-argument-types) such as `ts.file_exists`:

```python
ALGORITHMS = ["md5", "sha1", "sha256", "sha512"]


if __name__ == '__main__':
    parser.add_argument("files", nargs="+", type=ts.file_exists, help="files to be hashed")
    parser.add_argument("-a", "--algorithm", choices=ALGORITHMS, default="sha256", help="hash algorithm")
```

-----

## 4. Initialize and write the logic

`initialize(...)` parses the arguments into the global `args`, configures the global `logger`, and turns on the requested features. Here we add the `--demo` option (also triggered when no argument is given) and the timing options:

```python
    initialize(add_demo=True, add_time=True, noargs_action="demo")
    for f in args.files:
        logger.debug(f"Hashing '{f}' with {args.algorithm}...")
        h = getattr(hashlib, f"{args.algorithm}_file")(f)
        print(f"{h}  {f}")
```

`hashlib` is preimported and [enhanced](enhancements.md#hashlib) with a `[algorithm]_file` function for each algorithm, which hashes a file block per block.

??? example "The complete `hasher.py`"

    ```python
    #!/usr/bin/python3
    # -*- coding: UTF-8 -*-
    from tinyscript import *


    __author__    = "John Doe"
    __email__     = "john.doe@example.com"
    __version__   = "1.0"
    __copyright__ = ("J. Doe", 2025)
    __license__   = "agpl-3.0"
    __doc__       = """
    This tool computes the hash of one or more files.
    """
    __examples__  = ["hasher.py", "-a md5 hasher.py README.md"]

    ALGORITHMS = ["md5", "sha1", "sha256", "sha512"]


    if __name__ == '__main__':
        parser.add_argument("files", nargs="+", type=ts.file_exists, help="files to be hashed")
        parser.add_argument("-a", "--algorithm", choices=ALGORITHMS, default="sha256", help="hash algorithm")
        initialize(add_demo=True, add_time=True, noargs_action="demo")
        for f in args.files:
            logger.debug(f"Hashing '{f}' with {args.algorithm}...")
            h = getattr(hashlib, f"{args.algorithm}_file")(f)
            print(f"{h}  {f}")
    ```

-----

## 5. Run it

![Running a Tinyscript tool](demos/run.svg)

The full help, built from the metadata, the arguments and the enabled features:

```console
$ python hasher.py --help
hasher.py 1.0
Author   : John Doe (john.doe@example.com)
Copyright: © 2025-2026 J. Doe
License  : GNU Affero General Public License v3.0

This tool computes the hash of one or more files.

usage: python hasher.py [-a {md5,sha1,sha256,sha512}] [--demo] [-h] [--help]
                        [--stats] [--timings] [-v]
                        files [files ...]

positional arguments:
  files    files to be hashed

options:
  -a {md5,sha1,sha256,sha512}, --algorithm {md5,sha1,sha256,sha512}
                        hash algorithm (default: sha256)

extra arguments:
  --demo           demonstrate a random example
  -h               show usage message and exit
  --help           show this help message and exit
  -v, --verbose    verbose mode (default: False)

timing arguments:
  --stats      display execution time stats at exit (default: False)
  --timings    display time stats during execution (default: False)

Usage examples:
  python hasher.py hasher.py
  python hasher.py -a md5 hasher.py README.md
```

`-h` only shows the usage line; `--help` shows everything (see [short/long help](shaping.md#shortlong-help)).

A normal run, then a verbose one (`-v` shows the `logger.debug` messages):

```console
$ python hasher.py README.md
5891b5b522d5df086d0ff0b110fbd9d21bb4fc7163af34d08286a2e846f6be03  README.md
$ python hasher.py hasher.py README.md -v
22:49:04 [DEBUG] Hashing 'hasher.py' with sha256...
22:49:04 [DEBUG] Hashing 'README.md' with sha256...
fe2568c6e51cec450e5cbe051929240b54ca81984ae577531a71874c6cde6b0c  hasher.py
5891b5b522d5df086d0ff0b110fbd9d21bb4fc7163af34d08286a2e846f6be03  README.md
```

The argument type rejects bad input with a clear message:

```console
$ python hasher.py -a md5 nope.txt
usage: python hasher.py [-a {md5,sha1,sha256,sha512}] [--demo] [-h] [--help]
                        [--stats] [--timings] [-v]
                        files [files ...]
python hasher.py: error: argument files: invalid existing file value: 'nope.txt'
```

The features added by `initialize(...)`:

```console
$ python hasher.py README.md --stats
5891b5b522d5df086d0ff0b110fbd9d21bb4fc7163af34d08286a2e846f6be03  README.md
22:49:05 [TIME] Total time: 0.002801179885864258 seconds
$ python hasher.py
fe2568c6e51cec450e5cbe051929240b54ca81984ae577531a71874c6cde6b0c  hasher.py
```

Without arguments, `noargs_action="demo"` runs a random example from `__examples__` instead of failing.

-----

## Next steps

- [Building a tool](usage.md) walks through each step in more detail (metadata, initialization, validation, exit handlers, reporting).
- [Tool shaping](shaping.md) covers the help message: banner, styling, multi-level help, argument groups, subcommands.
- [Utility features](utility.md) details every feature that `initialize(...)` can enable.
- The [reference](reference.md) lists all parameters, metadata fields and constants.
