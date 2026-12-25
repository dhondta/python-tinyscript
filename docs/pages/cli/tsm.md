# Tiny Scripts Manager (`tsm`)

`tsm` is installed with Tinyscript. It creates new scripts from a template and installs ready-made Tinyscript tools from remote lists of scripts (*sources*).

```console
$ tsm --help
Tiny Scripts Manager 1.32.2
[...]

usage: tsm [-h] [--help] [--version] [-v]
           {add-source,list,install,new,remove-source,search,show,sign-list,update}
           ...

positional arguments:
  {add-source,list,install,new,remove-source,search,show,sign-list,update}
                        command to be executed
    add-source          add a source for installing scripts
    list                list all installable scripts
    install             install a script from a source
    new                 make a new script
    remove-source       remove a source of scripts
    search              search for available script among the locally cached sources
    show                show the details of a script, with the README.md next to it
    sign-list           set the hashes of a local list of scripts and sign it
    update              update the list of publicly available scripts
```

Without a command, `tsm` starts a [wizard](../utility.md#starting-a-wizard) that asks for the arguments.

**Command** | **Arguments and options**
--- | ---
`new NAME` | `-t`/`--target {pybots.HTTPBot,pybots.JSONBot,pybots.TCPBot}`
`add-source URL` | `-f`/`--fetch`, `-k`/`--key KEY`
`remove-source URL` |
`update` | `-s`/`--source URL [URL ...]`
`list` |
`search [PATTERN]` | `-e`/`--extended`, `-f`/`--fetch`, `-s`/`--source URL`
`show NAME` | `-s`/`--source URL`
`install NAME` | `-f`/`--force`, `-m`/`--mode MODE`, `-s`/`--source URL`
`sign-list PATH` | `-k`/`--key KEY`, `-n`/`--no-sign`

-----

## Shell completion

`tsm` completes its commands and options, the names of the cached scripts (`install`, `search` and `show`) and the URLs of the sources (`remove-source` and `-s`/`--source`). In Bash, enable it by adding this line to `~/.bashrc` (`register-python-argcomplete` is installed with Tinyscript, through [`argcomplete`](https://github.com/kislyuk/argcomplete)):

```bash
eval "$(register-python-argcomplete tsm)"
```

Then, in a new shell:

```console
$ tsm show stego[TAB][TAB]
stegobpcs     stegoemd      stegohs       stegolsb      stegolsbmr    stegopalette  stegopit      stegoppm      stegopvd      stegosudoku
```

The names come from the local cache, hence run `tsm update` first. With `-s`/`--source` before the name, only the scripts of this source are proposed.

-----

## Files

`tsm` keeps its state in Tinyscript's configuration folder (`~/.config/tinyscript/` on Linux):

- `sources.conf`: the list of source URLs, one per line (lines starting with `#` are ignored), each optionally followed by `signed-by=` and the fingerprints of the keys its list is signed with (see [Signed sources](#signed-sources)). It is created with the default source, the [list of the author's scripts](https://raw.githubusercontent.com/dhondta/python-tinyscript/scripts-list/docs/scripts.list).
- `cache.json`: the links to the scripts of each source (and their SHA256 hashes), filled by `update`, and the metadata fetched by `search --fetch` and `install`.
- `gnupg/`: the OpenPGP keyring holding the keys imported with `add-source --key`, separate from the user's own keyring.

A source is a plain text file with one script URL per line. The script name is the URL's file name without its extension, unless an alias is given after a `|`:

```text
# comment lines are ignored
https://gist.githubusercontent.com/dhondta/d2151c82dcd9a610a7380df1c6a0272c/raw/stegolsb.py
https://gist.githubusercontent.com/dhondta/82a7919f8aafc1393c37c2d0f06b77e8/raw/word-list-filter.py|wlf
```

A line whose URL ends with `.list` is a nested list: `update` fetches it too and caches its scripts under the source that includes it, at any depth. Relative URLs are resolved against the URL of the list that holds them, and a list that was already fetched (e.g. in a cycle) is skipped with a warning. If a nested list cannot be downloaded, the error is reported and the scripts of the other lists are still cached.

```text
https://example.com/scripts/crypto.list
forensics/tools.list
forensics/file-carver.py|carver
```

A script or a nested list can be pinned to a SHA256 hash with a `#sha256=` fragment (the URL fragment is not sent to the server, so that tools unaware of it are not affected): `install` refuses a script that does not match its hash, and `update` ignores a nested list that does not match its own.

```text
https://gist.githubusercontent.com/dhondta/d2151c82dcd9a610a7380df1c6a0272c/raw/stegolsb.py#sha256=0f3b...c2a1
forensics/tools.list#sha256=9e1d...47b0
```

-----

## Signed sources

As with APT, the integrity of a source can be verified with GnuPG (`gpg` must be installed), so that a compromised or spoofed server cannot make `tsm` install a modified script:

1. the list is signed with a detached, ASCII-armored signature published next to it, at the same URL with `.asc` appended (e.g. `scripts.list.asc`), like APT's `Release.gpg`;
2. the list gives the SHA256 hash of each script and nested list, like APT's `Packages` files, so that the signature of the list covers everything it leads to;
3. the source is bound to the keys it is signed with, like APT's `signed-by`: a key imported for a source does not validate the other sources.

`add-source` with `-k`/`--key` (a file or a URL) imports the public key into the keyring of `tsm` and records its fingerprint in `sources.conf`; combined with `--fetch`, the source is only added if its signature is valid:

```console
$ tsm add-source https://example.com/scripts.list --key https://example.com/key.asc --fetch
01:23:45 [INFO] Imported key 0123456789ABCDEF0123456789ABCDEF01234567
01:23:45 [INFO] Fetching source 'https://example.com/scripts.list'...
01:23:45 [INFO] Added source 'https://example.com/scripts.list' (signed)
```

`update` then rejects a signed source whose signature is missing or not a good signature from one of its keys (unknown, expired or revoked key), and removes it from the cache until it verifies again. Within a signed source, a nested list must match its SHA256 hash or, if it has none, have a valid signature of its own, and a script without a hash is ignored. `install` verifies the hash of the downloaded script:

```console
$ tsm install stegolsb
01:23:45 [ERROR] Script 'stegolsb' does not match the SHA256 hash of its list ; not installed (run 'tsm update' if the list changed)
```

A source without a key is still supported, with a warning at each update; the hashes it gives, if any, are verified too.

The default source, the [list of the author's scripts](https://raw.githubusercontent.com/dhondta/python-tinyscript/scripts-list/docs/scripts.list), is signed with the author's key, which is bundled with Tinyscript ([`scripts.key.asc`](https://github.com/dhondta/python-tinyscript/blob/main/src/tinyscript/scripts.key.asc), fingerprint `5C58 C88F 7950 BB42 2C2C  68E2 3A02 1447 CFBC 5AB0`): it is verified without any `signed-by=` in `sources.conf`. If `gpg` is not installed, its signature is not verified (with a warning), but its scripts are still checked against the hashes of the list.

This list is maintained as [`docs/scripts.list`](https://github.com/dhondta/python-tinyscript/blob/main/docs/scripts.list) in the repository, and published with its hashes and signature on the `scripts-list` branch by a workflow, on every change and daily (see [Continuous integration](../contributing.md#continuous-integration)). Former versions of `tsm` used the unsigned list of the `main` branch: `tsm` replaces it with the signed one in `sources.conf` and drops its cached scripts.

### Publishing a signed list

`sign-list` sets (or refreshes) the `#sha256=` hash of every line of a local list, downloading the scripts with an absolute URL and reading the files with a relative one, then signs the list with the user's default GnuPG key, or the one given with `-k`/`--key`. Nested lists with a relative link are processed first, so that their hash is the one of their updated content; they are pinned by the hash, hence do not need a signature. `-n`/`--no-sign` only sets the hashes.

```console
$ tsm sign-list scripts.list -k 0123456789ABCDEF
01:23:45 [INFO] Hashes of '/home/user/scripts/scripts.list' updated
01:23:45 [INFO] Signature written to '/home/user/scripts/scripts.list.asc' (key 0123456789ABCDEF0123456789ABCDEF01234567)
```

Publish `scripts.list` and `scripts.list.asc` together, along with the public key (e.g. `gpg --armor --export 0123456789ABCDEF > key.asc`). As the list pins the content of each script, it must be signed again whenever a script changes.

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
00:12:34 [INFO] Fetching source 'https://raw.githubusercontent.com/dhondta/python-tinyscript/scripts-list/docs/scripts.list'...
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
  Source: https://raw.githubusercontent.com/dhondta/python-tinyscript/scripts-list/docs/scripts.list
  Info  :
    - Author   : Alexandre D'Hondt
    - Version  : 1.2
    - Copyright: © 2020-2023 A. D'Hondt
    - License  : GNU General Public License v3.0

[...]
```

-----

## Showing a script

`show` displays the details of a script before installing it: its URL, source and SHA256 hash, whether (and which version) it is installed, the metadata of the script, then its description, from the `README.md` next to it (e.g. in the same Gist, or in the same folder of a repository: the URL of the script with its file name replaced by `README.md`). In a terminal, the README is rendered; otherwise, it is printed as is. Without a README, the docstring (`__doc__`) of the script is shown instead. As with `install`, the first source of `sources.conf` that has the script wins, unless `-s`/`--source` is given.

```console
$ tsm show wlf
wlf
  URL   : https://gist.githubusercontent.com/dhondta/82a7919f8aafc1393c37c2d0f06b77e8/raw/word-list-filter.py
  Source: https://raw.githubusercontent.com/dhondta/python-tinyscript/scripts-list/docs/scripts.list
  SHA256: c0b8a163880eb8d5f8f967489394191e0f41fbc77cba0413dbe8bda2dcd53e90
  Local : not installed
  Info  :
    - Author   : Alexandre D'Hondt
    - Version  : 1.3
    - Copyright: © 2026 A. D'Hondt
    - License  : GNU Affero General Public License v3.0

## WLF

This [Tinyscript](https://github.com/dhondta/python-tinyscript)-based tool allows to filter a wordlist from STDIN to STDOUT or an output file. This is particularly interesting for dictionary attacks.
[...]
```

The script is downloaded to read its metadata (which is also cached, as with `search --fetch`), and `show` fails if it does not match the SHA256 hash of its list. The README is not covered by the hashes and the signature of the list: it is only displayed, with its control characters removed so that it cannot send escape sequences to the terminal.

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
