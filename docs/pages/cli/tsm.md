# Tiny Scripts Manager (`tsm`)

`tsm` is installed with Tinyscript. It creates new scripts from a template and installs ready-made Tinyscript tools from remote lists of scripts (*sources*).

```console
$ tsm --help
Tiny Scripts Manager 1.31.3
[...]

usage: tsm [-h] [--help] [--version] [-v]
           {add-source,list,install,new,remove-source,search,update} ...

positional arguments:
  {add-source,list,install,new,remove-source,search,update}
                        command to be executed
    add-source          add a source for installing scripts
    list                list all installable scripts
    install             install a script from a source
    new                 make a new script
    remove-source       remove a source of scripts
    search              search for available script among the locally cached sources
    update              update the list of publicly available scripts
```

Without a command, `tsm` starts a [wizard](../utility.md#starting-a-wizard) that asks for the arguments.

**Command** | **Arguments and options**
--- | ---
`new NAME` | `-t`/`--target {pybots.HTTPBot,pybots.JSONBot,pybots.TCPBot}`
`add-source URL` | `-f`/`--fetch`
`remove-source URL` |
`update` | `-s`/`--source URL [URL ...]`
`list` |
`search [PATTERN]` | `-e`/`--extended`, `-f`/`--fetch`, `-s`/`--source URL`
`install NAME` | `-f`/`--force`, `-m`/`--mode MODE`, `-s`/`--source URL`

-----

## Files

`tsm` keeps its state in Tinyscript's configuration folder (`~/.config/tinyscript/` on Linux):

- `sources.conf`: the list of source URLs, one per line (lines starting with `#` are ignored). It is created with the default source, the [list of the author's scripts](https://raw.githubusercontent.com/dhondta/python-tinyscript/main/docs/scripts.list).
- `cache.json`: the links to the scripts of each source, filled by `update`, and the metadata fetched by `search --fetch` and `install`.

A source is a plain text file with one script URL per line. The script name is the URL's file name without its extension, unless an alias is given after a `|`:

```text
# comment lines are ignored
https://gist.githubusercontent.com/dhondta/d2151c82dcd9a610a7380df1c6a0272c/raw/stegolsb.py
https://gist.githubusercontent.com/dhondta/82a7919f8aafc1393c37c2d0f06b77e8/raw/word-list-filter.py|wlf
```

-----

## Creating a script from the template

`new` creates `NAME.py` in the current folder from a [template](https://github.com/dhondta/python-tinyscript/blob/main/src/tinyscript/template.py) with the classical structure: imports, metadata, and the `__main__` block. The name must start with a letter and contain only letters, digits, `-` and `_`.

```console
$ tsm new my-script

$ cat my-script.py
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

`-t`/`--target` adds the import and a code skeleton for a bot of the [PyBots library](https://github.com/dhondta/python-pybots):

```console
$ tsm new my-bot -t pybots.HTTPBot
```

-----

## Adding or removing a source

```console
$ tsm add-source https://example.com/sources.list
01:23:45 [INFO] Added source 'https://example.com/sources.list'

$ tsm remove-source https://example.com/sources.list
01:24:56 [INFO] Removed source 'https://example.com/sources.list'
```

With `-f`/`--fetch`, `add-source` downloads the list first, caches its scripts, and only adds the source if the download succeeds:

```console
$ tsm add-source https://example.com/sources.list --fetch
01:34:56 [INFO] Fetching source 'https://example.com/sources.list'...
01:34:56 [ERROR] 'https://example.com/sources.list' cannot be opened (status code: 404 - Not Found)
```

-----

## Updating the scripts inventory

`update` downloads every source of `sources.conf` and caches the links to their scripts. Run it before `list`, `search` or `install`. With `-s`/`--source`, it only downloads the given sources, which don't need to be in `sources.conf`.

```console
$ tsm update
00:12:34 [INFO] Fetching source 'https://raw.githubusercontent.com/dhondta/python-tinyscript/main/docs/scripts.list'...
```

-----

## Listing and searching scripts

`list` prints the names of all the cached scripts, sorted:

```console
$ tsm list
audio-assembler
clippercms-shell-uploader
[...]
wlf
wp-log-parser
```

`search` takes a regular expression (all scripts by default) and matches it against the script names, or also against their URLs with `-e`/`--extended`. `-s`/`--source` limits the search to one source, and `-f`/`--fetch` downloads the beginning of each matching script to display its metadata:

```console
$ tsm search stego --fetch
stegolsb
  URL   : https://gist.githubusercontent.com/dhondta/d2151c82dcd9a610a7380df1c6a0272c/raw/stegolsb.py
  Source: https://raw.githubusercontent.com/dhondta/python-tinyscript/main/docs/scripts.list
  Info  :
    - Author   : Alexandre D'Hondt
    - Version  : 1.2
    - Copyright: © 2020-2023 A. D'Hondt
    - License  : GNU General Public License v3.0

[...]
```

-----

## Installing a script

`install` downloads a script and saves it, executable, in the first of `~/.bin`, `~/.local/bin` and `~/.opt/bin` that is in the `PATH` (or else in the first writable folder of the `PATH`). When the name exists in several sources, the first source of `sources.conf` wins, unless `-s`/`--source` is given.

```console
$ tsm install wlf
00:01:23 [INFO] Script 'wlf' installed
```

An existing script is only replaced with `-f`/`--force`, and only if the remote version is not lower than the local one:

```console
$ tsm install stegopit --force
00:12:34 [INFO] Script 'stegopit' updated
```

```console
$ tsm install custom-script --source https://example.com/sources.list
01:23:45 [INFO] Script 'custom-script' installed
```

`-m`/`--mode` sets the file permissions (`750` by default):

```console
$ tsm install stegopvd --mode 770
12:34:56 [INFO] Script 'stegopvd' installed
```

See the [script gallery](../examples-rl/gallery.md) for the scripts of the default source.
