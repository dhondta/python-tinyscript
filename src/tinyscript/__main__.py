# PYTHON_ARGCOMPLETE_OK
import hashlib
import requests
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urljoin

from tinyscript import *
from tinyscript.helpers import copyright, file_mode, license, url, urlparse, Path
from tinyscript.template import new as new_script, TARGETS

from tinyscript.__info__ import __author__, __copyright__, __email__, __license__, __version__


__script__ = "Tiny Scripts Manager"
__examples__ = [
    "add-source https://example.com/scripts.list --fetch",
    "add-source https://example.com/scripts.list --key https://example.com/key.asc --fetch",
    "install wlf",
    "install stegopit --force",
    "install stegopvd --mode 666",
    "new test",
    "new my-script -t pybots.HTTPBot",
    "remove-source https://example.com/scripts.list",
    "search '.*test.*' --extended",
    "show wlf",
    "sign-list docs/scripts.list -k 0123456789ABCDEF",
    "update",
    "update -s https://example.com/scripts.list",
]
__doc__      = """
This tool allows to quickly create a new Tinyscript script/tool from a template.
"""


for _bin in ["~/.bin", "~/.local/bin", "~/.opt/bin"]:
    BIN = Path(_bin, expand=True, create=True)
    if BIN.is_in_path_env_var():
        break
    BIN = None
if BIN is None:
    for p in os.environ['PATH'].split(os.pathsep):
        p = Path(p, expand=True)
        if p.is_writable():
            BIN = p
            break

CACHE = ts.ConfigPath("tinyscript", create=True).joinpath("cache.json")
# the default source is signed with the author's key, bundled with Tinyscript
DEFAULT_KEY = "5C58C88F7950BB422C2C68E23A021447CFBC5AB0"
DEFAULT_KEY_FILE = Path(__file__).dirname.joinpath("scripts.key.asc")
# the default source is published (with the hashes of the scripts and its signature) on the scripts-list branch by the
#  scripts-list workflow ; the list of the main branch is its unsigned version, the default source of former versions
DEFAULT_SOURCE = "https://raw.githubusercontent.com/dhondta/python-tinyscript/scripts-list/docs/scripts.list"
LEGACY_SOURCE = "https://raw.githubusercontent.com/dhondta/python-tinyscript/main/docs/scripts.list"
DUNDERS = ["__author__", "__email__", "__version__", "__copyright__", "__license__"]
KEYRING = ts.ConfigPath("tinyscript").joinpath("gnupg")
SOURCES = ts.ConfigPath("tinyscript").joinpath("sources.conf")
if not SOURCES.exists():
    SOURCES.write_text(DEFAULT_SOURCE)
TIMEOUT = 2


def _migrate():
    """ Replace the former default source with the signed one in sources.conf (keeping a single occurrence), and drop
     its cached scripts, which have no hash. """
    lines, new = SOURCES.read_text().splitlines(True), []
    first = lambda l: (l.split() or [""])[0]
    if all(first(l) != LEGACY_SOURCE for l in lines):
        return
    seen = any(first(l) == DEFAULT_SOURCE for l in lines)
    for l in lines:
        if first(l) == LEGACY_SOURCE:
            if seen:
                continue
            l, seen = l.replace(LEGACY_SOURCE, DEFAULT_SOURCE, 1), True
        new.append(l)
    SOURCES.write_text("".join(new))
    if CACHE.exists():
        try:
            cache = json.loads(CACHE.read_text())
        except json.decoder.JSONDecodeError:
            return
        if cache.pop(LEGACY_SOURCE, None) is not None:
            CACHE.write_text(json.dumps(cache, indent=2))
    logger.info(f"Default source replaced with '{DEFAULT_SOURCE}' (signed)")


_migrate()


def _complete_script(parsed_args=None, **kwargs):
    """ Shell completion: names of the cached scripts (of the source given with -s/--source, if any). """
    source = getattr(parsed_args, "source", None)
    return sorted({name for _, _, scripts in _iter_sources(source) for name in scripts.keys()})


def _complete_source(**kwargs):
    """ Shell completion: URLs of the sources from sources.conf. """
    return list(_get_sources().keys())


__add_fetch = lambda p, **kw: p.add_argument("-f", "--fetch", action="store_true", help="fetch the target URL", **kw)
__add_name = lambda p, **kw: p.add_argument("name", type=ts.str_matches(r"^[a-z][0-9a-z]*([-_]?[0-9a-z]+)*$", re.I),
                                            help="name of the script (without the .py extension)", **kw)
__add_src = lambda p, **kw: p.add_argument("-s", "--source", type=url, help="specific source for searching",
                                           completer=_complete_source, **kw)
__add_url = lambda p, **kw: p.add_argument("url", type=url, help="URL of a list of scripts", **kw)


def __version(s):
    """ Parse a version string, considering a missing or invalid version as version 0. """
    from packaging.version import InvalidVersion, Version
    try:
        return Version(s)
    except (InvalidVersion, TypeError):
        return Version("0")


def __download(url, raw=False, quiet=False, **kw):
    """ Download the resource at the given URL ; return its content (bytes if raw, else text) and its metadata. Errors
     are logged in debug mode only if quiet. """
    log = logger.debug if quiet else logger.error
    try:
        with requests.get(url, allow_redirects=True, stream=True, timeout=TIMEOUT, **kw) as resp:
            resp.raise_for_status()
            content = b"".join(chunk for chunk in resp.iter_content(chunk_size=4096))
            return (content, {}) if raw else (content.decode(), _parse_metadata(content.decode()))
    except requests.exceptions.Timeout:
        log(f"Request for '{url}' timed out")
    except requests.exceptions.TooManyRedirects:
        log(f"Too many redirects for '{url}'")
    except requests.exceptions.RequestException as e:
        resp = e.response
        # a Response object evaluates to False when its status code is an error, hence the explicit test against None
        if resp is not None:
            log(f"'{url}' cannot be opened (status code: {resp.status_code} - {resp.reason})")
        else:
            log(str(e))
    return None, {}


def _fetch_list(url, scripts, seen, keys=None, sha256=None):
    """ Add the scripts of the list at the given URL to the scripts dictionary, following nested lists.

    A line whose link ends with ".list" is a nested list ; relative links are resolved against the URL of the list that
     holds them, and a list that was already fetched (e.g. a cycle) is skipped.

    The list is verified against the SHA256 hash given by its parent list if any, or else, when the source is signed
     (keys holds the fingerprints of its signing keys), against its detached signature (URL + ".asc"). In a signed
     source, a script without a SHA256 hash is ignored, as its integrity could not be verified when installing it. """
    content, _ = __download(url, raw=True)
    if content is None:
        return False
    if sha256:
        if hashlib.sha256(content).hexdigest() != sha256:
            logger.error(f"List '{url}' does not match its SHA256 hash")
            return False
    elif keys:
        sig, _ = __download(url + ".asc", raw=True)
        if sig is None or not _verify(content, sig, keys):
            logger.error(f"List '{url}' has no valid signature from {', '.join(keys)}")
            return False
    for l in content.decode().split("\n"):
        l = l.strip()
        if l == "" or l.startswith("#"):
            continue
        try:
            link, alias = l.split("|")
        except ValueError:
            link, alias = l, None
        link, h = _split_hash(urljoin(url, link.strip()))
        if Path(urlparse(link).path).suffix == ".list":
            if link in seen:
                logger.warning(f"List '{link}' already fetched")
                continue
            seen.add(link)
            logger.info(f"Fetching nested list '{link}'...")
            _fetch_list(link, scripts, seen, keys, h)
            continue
        name = (alias or "").strip() or Path(urlparse(link).path).stem
        if keys and h is None:
            logger.warning(f"Script '{name}' ignored (no SHA256 hash in a signed list)")
            continue
        scripts[name] = {'link': link}
        if h:
            scripts[name]['sha256'] = h
    return True


def _fetch_source(target, keys=None):
    target = target.strip(" \r\n")
    logger.info(f"Fetching source '{target}'...")
    if keys and shutil.which("gpg") is None:
        if target != DEFAULT_SOURCE:
            logger.error(f"gpg is not installed ; the signature of source '{target}' cannot be verified")
            return False
        # do not break tsm for the users of the default source without gpg (e.g. on Windows) ; the scripts are then
        #  still verified against the hashes of the list
        logger.warning("gpg is not installed ; the signature of the default source is not verified")
        keys = None
    elif not keys:
        logger.warning(f"Source '{target}' is not signed ; the integrity of its scripts relies on HTTPS only")
    elif DEFAULT_KEY in keys:
        # (re)import the bundled key, so that a key renewed in a new release of Tinyscript is taken into account
        _import_key(str(DEFAULT_KEY_FILE), quiet=True)
    CACHE.touch()
    with CACHE.open() as f:
        try:
            cache = json.load(f)
        except json.decoder.JSONDecodeError:
            cache = {}
    old, new = cache.pop(target, {}), {}
    if not _fetch_list(target, new, {target}, keys):
        _update_cache(cache)
        return False
    # keep the metadata fetched with 'search --fetch' or 'install' for the scripts that did not change
    for name, data in new.items():
        prev = old.get(name, {})
        if prev.get('link') == data['link'] and prev.get('sha256') == data.get('sha256'):
            new[name] = {**prev, **data}
    cache[target] = new
    _update_cache(cache)
    return True


def _get_sources():
    """ Sources from sources.conf, as a dictionary mapping their URLs to the fingerprints of their signing keys.

    Each line holds a URL, optionally followed by "signed-by=" and comma-separated fingerprints. The default source is
     signed by the bundled key of the author unless sources.conf says otherwise. """
    r = {}
    if SOURCES.exists():
        with SOURCES.open() as f:
            for l in f:
                tokens = l.strip(" \r\n").split()
                if len(tokens) == 0 or tokens[0].startswith("#"):
                    continue
                keys = []
                for t in tokens[1:]:
                    if t.startswith("signed-by="):
                        keys.extend(k.upper() for k in t.split("=", 1)[1].split(",") if k)
                r[tokens[0]] = keys or ([DEFAULT_KEY] if tokens[0] == DEFAULT_SOURCE else [])
    return r


def _gpg(*args, data=None, keyring=True):
    """ Run gpg (with the keyring of tsm, or else the default one of the user) ; return its status output. """
    cmd, cwd = ["gpg", "--status-fd", "1"], None
    if keyring:
        KEYRING.mkdir(mode=0o700, parents=True, exist_ok=True)
        # use a relative path, as the gpg provided with Git for Windows does not support absolute ones like "C:\\..."
        cmd, cwd = cmd + ["--homedir", ".", "--batch", "--no-tty"], str(KEYRING)
    try:
        p = subprocess.run(cmd + list(args), input=data, capture_output=True, timeout=300, cwd=cwd)
    except FileNotFoundError:
        logger.error("gpg is not installed")
        return None
    return p


def _import_key(key, quiet=False):
    """ Import the OpenPGP key(s) from the given file or URL into the keyring of tsm ; return their fingerprints. """
    if re.match(r"https?://", key):
        data, _ = __download(key, raw=True)
        if data is None:
            return []
    else:
        try:
            data = Path(key, expand=True).read_bytes()
        except OSError as e:
            logger.error(f"Cannot read key '{key}' ({e})")
            return []
    p = _gpg("--with-colons", "--import-options", "show-only", "--import", data=data)
    if p is None:
        return []
    fprs, prev = [], None
    for l in p.stdout.decode(errors="replace").splitlines():
        fields = l.split(":")
        if fields[0] == "fpr" and prev == "pub":
            fprs.append(fields[9].upper())
        prev = fields[0]
    if len(fprs) == 0:
        logger.error(f"No valid OpenPGP key in '{key}'")
        return []
    # do not rely on the exit code: gpg also fails when it cannot start its agent once the keys are imported (e.g. when
    #  the path of the keyring is too long for a socket)
    p = _gpg("--import", data=data)
    status = [l.split() for l in p.stdout.decode(errors="replace").splitlines()]
    if not set(fprs) <= {s[3].upper() for s in status if s[:2] == ["[GNUPG:]", "IMPORT_OK"] and len(s) > 3}:
        logger.error(f"Importing the OpenPGP key in '{key}' failed ({p.stderr.decode(errors='replace').strip()})")
        return []
    for fpr in fprs:
        if not quiet:
            logger.info(f"Imported key {fpr}")
    return fprs


def _info(meta):
    """ Format the metadata fields (author, version, copyright, ...) of a script, cached or parsed from its content. """
    dunders = [d.strip("_") for d in DUNDERS if d.strip("_") in meta.keys()]
    if len(dunders) == 0:
        return ""
    maxl, s = max(map(len, dunders)), "  Info  :\n"
    for k in dunders:
        v = meta[k]
        if k == "author":
            s += "    - " + ("{: <%d}: {}" % maxl).format(k.capitalize(), v) + ["\n", ""]["email" in dunders]
        elif k == "email":
            if "author" in dunders:
                s += f" ({v})\n"
        else:
            func = globals().get(k, lambda s: s)
            try:
                v = ast.literal_eval(v)
            except:
                pass
            v = func(*v) if isinstance(v, tuple) else func(v)
            s += "    - " + ("{: <%d}: {}" % maxl).format(k.capitalize(), v) + "\n"
    return s


def _iter_sources(source=None):
    if CACHE.exists():
        with CACHE.open() as f:
            cache = json.load(f)
        if source:
            try:
                yield cache, source, cache[source]
            except KeyError:
                logger.error(f"Source '{source}' does not exist")
        else:
            for source, scripts in cache.items():
                yield cache, source, scripts
    else:
        logger.warning("No cache available ; please use 'tsm update' to get script links from sources")


def _docstring(content):
    """ Get the __doc__ of a script from its content, without running it. """
    try:
        for node in ast.parse(content).body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "__doc__" for t in node.targets):
                return ast.literal_eval(node.value)
    except (SyntaxError, ValueError):
        pass


def _parse_metadata(content):
    meta = {}
    for l in content.split("\n"):
        m = re.match(r"__([a-z]+)__", l)
        if m:
            meta[m.group(1)] = l.split("=", 1)[1].strip(" \"")
    return meta


def _sign_list(path, key=None, seen=None):
    """ Set the SHA256 hash of every script and nested list of a local list (nested lists with a relative link are
     processed first, as local files), then sign it with a detached signature (path + ".asc") if key is not False. """
    path, seen, lines = Path(path, expand=True).absolute(), seen or set(), []
    seen.add(str(path))
    for l in path.read_text(encoding="utf-8").split("\n"):
        line = l.strip()
        if line == "" or line.startswith("#"):
            lines.append(l)
            continue
        try:
            link, alias = line.split("|")
        except ValueError:
            link, alias = line, None
        link, _ = _split_hash(link.strip())
        if urlparse(link).scheme:
            content, _ = __download(link, raw=True)
            if content is None:
                return False
        else:
            local = path.dirname.joinpath(link)
            if local.suffix == ".list" and str(local) not in seen and not _sign_list(local, False, seen):
                return False
            content = local.read_bytes()
        lines.append(f"{link}#sha256={hashlib.sha256(content).hexdigest()}" + (f"|{alias.strip()}" if alias else ""))
    path.write_bytes("\n".join(lines).encode())
    logger.info(f"Hashes of '{path}' updated")
    if key is False:
        return True
    p = _gpg(*(["--local-user", key] if key else []), "--yes", "--armor", "--detach-sign", "--output",
             str(path) + ".asc", str(path), keyring=False)
    if p is None or p.returncode != 0:
        logger.error(f"Signing '{path}' failed" + ("" if p is None else f" ({p.stderr.decode().strip()})"))
        return False
    fpr = [l.split()[-1] for l in p.stdout.decode().splitlines() if l.startswith("[GNUPG:] SIG_CREATED")]
    logger.info(f"Signature written to '{path}.asc'" + (f" (key {fpr[0]})" if fpr else ""))
    return True


def _split_hash(link):
    """ Split a link into the link without its "#sha256=..." fragment and the hash (None if no such fragment). """
    u = urlparse(link)
    m = re.fullmatch(r"sha256=([0-9a-fA-F]{64})", u.fragment)
    return (u._replace(fragment="").geturl(), m.group(1).lower()) if m else (link, None)


def _update_cache(cache):
    with CACHE.open('w') as f:
        json.dump(cache, f, indent=2)


def _verify(data, signature, keys):
    """ Check that the detached signature of data is a good signature from one of the keys (fingerprints). """
    with TemporaryDirectory() as d:
        Path(d, "data").write_bytes(data)
        Path(d, "data.asc").write_bytes(signature)
        p = _gpg("--verify", str(Path(d, "data.asc")), str(Path(d, "data")))
    if p is None:
        return False
    # GOODSIG is only issued for a good signature made by a key that is neither expired nor revoked, and VALIDSIG gives
    #  the fingerprints of the signing (sub)key and of its primary key
    status = [l.split() for l in p.stdout.decode(errors="replace").splitlines()]
    good = any(s[:2] == ["[GNUPG:]", "GOODSIG"] for s in status)
    return good and any(s[:2] == ["[GNUPG:]", "VALIDSIG"] and {s[2].upper(), s[-1].upper()} & set(keys)
                        for s in status if len(s) > 2)


def main():
    commands = parser.add_subparsers(dest="command", help="command to be executed")
    with commands.add_parser("add-source", help="add a source for installing scripts") as addsrc:
        __add_url(addsrc)
        __add_fetch(addsrc)
        addsrc.add_argument("-k", "--key", help="OpenPGP public key (file or URL) the list of scripts is signed with")
    with commands.add_parser("list", help="list all installable scripts") as slist:
        pass
    with commands.add_parser("install", help="install a script from a source") as install:
        __add_name(install, completer=_complete_script,
                   note="will install the first seen occurrence from sources if no source is specified")
        install.add_argument("-f", "--force", action="store_true", help="overwrite the script if it exists")
        install.add_argument("-m", "--mode", type=file_mode, default="750", help="custom file mode")
        __add_src(install)
    with commands.add_parser("new", help="make a new script") as new:
        __add_name(new)
        new.add_argument("-t", "--target", choices=TARGETS.keys(), help="target to be created")
    with commands.add_parser("remove-source", help="remove a source of scripts") as remsrc:
        __add_url(remsrc, completer=_complete_source)
    with commands.add_parser("search", help="search for available script among the locally cached sources") as search:
        search.add_argument("pattern", nargs="?", default=".*", help="pattern of script name",
                            completer=_complete_script)
        search.add_argument("-e", "--extended", action="store_true", help="search among the links too")
        __add_fetch(search)
        __add_src(search)
    with commands.add_parser("show", help="show the details of a script, with the README.md next to it") as show:
        __add_name(show, completer=_complete_script,
                   note="will show the first seen occurrence from sources if no source is specified")
        __add_src(show)
    with commands.add_parser("sign-list", help="set the hashes of a local list of scripts and sign it") as sign:
        sign.add_argument("path", help="local list of scripts")
        sign.add_argument("-k", "--key", help="signing key (default: the default key of gpg)")
        sign.add_argument("-n", "--no-sign", action="store_true", help="only set the hashes")
    with commands.add_parser("update", help="update the list of publicly available scripts") as update:
        update.add_argument("-s", "--source", nargs="*", type=url, help="set a source URL for a list of scripts",
                            completer=_complete_source)
    initialize(add_version=True, noargs_action="wizard", autocomplete=True)
    if args.command =="add-source":
        s, sources = args.url, _get_sources()
        if s in sources:
            logger.warning(f"Source '{s}' already exists")
        else:
            keys = None
            if args.key:
                keys = _import_key(args.key)
                if len(keys) == 0:
                    sys.exit(1)
            if not args.fetch or args.fetch and _fetch_source(s, keys):
                content = SOURCES.read_text() if SOURCES.exists() else ""
                with SOURCES.open('a') as f:
                    # one source per line, even if the file does not end with a newline
                    f.write(["", "\n"][content != "" and not content.endswith("\n")] + s +
                            (f" signed-by={','.join(keys)}" if keys else "") + "\n")
                logger.info(f"Added source '{s}'" + (" (signed)" if keys else ""))
    elif args.command == "install":
        if BIN is None:
            script = Path(args.name)
            logger.warning("Could not find a suitable path from the PATH environment variable to put the script in")
        else:
            script = BIN.joinpath(args.name)
        if script.exists() and not args.force:
            meta = _parse_metadata(script.read_text(encoding="utf-8"))
            v = meta.get('version')
            logger.warning((f"Script '{args.name}' already exists") + [f" (version: {v})", ""][v is None])
        else:
            local_v = __version(_parse_metadata(script.read_text(encoding="utf-8")).get('version')
                                if script.exists() else None)
            for cache, source, scripts in _iter_sources(args.source):
                if args.name in scripts.keys():
                    link, sha256 = scripts[args.name]['link'], scripts[args.name].get('sha256')
                    status = ["installed", "updated"][script.exists()]
                    content, _ = __download(link, raw=True)
                    if content is None:
                        continue
                    if sha256 and hashlib.sha256(content).hexdigest() != sha256:
                        logger.error(f"Script '{args.name}' does not match the SHA256 hash of its list ; not "
                                     f"{status} (run 'tsm update' if the list changed)")
                        sys.exit(1)
                    content = content.decode()
                    meta = _parse_metadata(content)
                    v = __version(meta.get('version'))
                    if v >= local_v:
                        script.write_text(content, encoding="utf-8")
                        cache[source][args.name].update(meta)
                        script.chmod(args.mode)
                        logger.info(f"Script '{args.name}' {status}" + (" (SHA256 verified)" if sha256 else ""))
                    else:
                        logger.warning("Remote script has a lower version, hence not updated")
                    _update_cache(cache)
                    break
    elif args.command == "list":
        l = []
        for _, _, scripts in _iter_sources():
            for s in scripts.keys():
                if s not in l:
                    l.append(s)
        for s in sorted(l):
            print(s)
    elif args.command == "new":
        new_script(args.name, args.target)
    elif args.command == "remove-source":
        s = args.url
        with SOURCES.open('r+') as f:
            sources = f.readlines()
            l = len(sources)
            new = [_ for _ in sources if (_.strip(" #\r\n").split() or [""])[0] != s]
            if l == len(new):
                logger.warning(f"'{s}' not found")
            else:
                f.seek(0)
                f.truncate()
                f.writelines(new)
                logger.info(f"Removed source '{s}'")
    elif args.command == "search":
        for cache, source, scripts in _iter_sources(args.source):
            for name, data in scripts.items():
                link = data['link']
                if re.search(args.pattern, name) or args.extended and re.search(args.pattern, link):
                    print(f"{name}\n  URL   : {link}\n  Source: {source}")
                    if args.fetch:
                        _, meta = __download(link, headers={'Range': "bytes=32-1024"})
                        cache[source][name] = {k: v for k, v in data.items() if k in ["link", "sha256"]}
                        cache[source][name].update(meta)
                        _update_cache(cache)
                    info = _info(cache[source][name])
                    if info:
                        print(info)
    elif args.command == "show":
        for cache, source, scripts in _iter_sources(args.source):
            if args.name not in scripts.keys():
                continue
            link, sha256 = scripts[args.name]['link'], scripts[args.name].get('sha256')
            content, _ = __download(link, raw=True)
            if content is not None:
                if sha256 and hashlib.sha256(content).hexdigest() != sha256:
                    logger.error(f"Script '{args.name}' does not match the SHA256 hash of its list (run 'tsm update' "
                                 "if the list changed)")
                    sys.exit(1)
                content = content.decode(errors="replace")
                cache[source][args.name] = {k: v for k, v in scripts[args.name].items() if k in ["link", "sha256"]}
                cache[source][args.name].update(_parse_metadata(content))
                _update_cache(cache)
            installed = BIN.joinpath(args.name) if BIN else Path(args.name)
            if installed.is_file():
                v = _parse_metadata(installed.read_text(encoding="utf-8", errors="replace")).get('version')
                installed = f"{installed}" + (f" (version: {v})" if v else "")
            print(f"{args.name}\n  URL   : {link}\n  Source: {source}" + (f"\n  SHA256: {sha256}" if sha256 else "") +
                  f"\n  Local : {installed if isinstance(installed, str) else 'not installed'}")
            info = _info(cache[source][args.name])
            if info:
                print(info.rstrip("\n"))
            # the README.md next to the script (e.g. in the same gist or folder) describes it ; unlike the script, it is
            #  not covered by the hashes and signature of the list, hence its control characters are removed so that it
            #  cannot send escape sequences to the terminal
            readme, _ = __download(urljoin(link, "README.md"), quiet=True)
            if readme is None:
                logger.debug("No README.md found next to the script ; using its docstring")
                readme = _docstring(content or "")
            if readme:
                readme = re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", readme).strip()
                print()
                if sys.stdout.isatty():
                    from rich.console import Console
                    from rich.markdown import Markdown
                    Console().print(Markdown(readme))
                else:
                    print(readme)
            break
        else:
            logger.error(f"Script '{args.name}' not found" + (f" in source '{args.source}'" if args.source else "") +
                         " ; use 'tsm update' to refresh the sources")
            sys.exit(1)
    elif args.command == "sign-list":
        if not _sign_list(args.path, False if args.no_sign else args.key):
            sys.exit(1)
    elif args.command == "update":
        sources = _get_sources()
        if args.source:
            for source in args.source:
                _fetch_source(source, sources.get(source))
        elif SOURCES.exists():
            for source, keys in sources.items():
                _fetch_source(source, keys)
        else:
            logger.warning(f"'{SOURCES}' does not exist")
