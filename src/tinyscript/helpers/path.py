"""Path-oriented structures derived from pathlib.Path.

"""
import errno
import importlib
import sys
from mimetypes import guess_type
from pathlib import Path as BasePath
from shutil import copy, copy2, copytree, rmtree
from tempfile import gettempdir, NamedTemporaryFile as TempFile

from .constants import *
from .data.types import is_dict, is_list, is_str
from .password import getpass, getrepass
from ..preimports import ctypes, os, random, re


__all__ = __features__ = ["Path", "ConfigPath", "CredentialsPath", "MirrorPath", "ProjectPath", "PythonPath",
                          "TempPath"]


DOUBLE_EXT = re.compile(r"^(.*?)(\.tar\.(?:br|bz2?|gz|lpaq|lzo?|xz|zst|Z))$")
MARKER     = "#TODO:"


# from Python 3.12, pathlib initializes a path in __init__ (and no more in __new__) and makes derived paths (e.g. with
#  joinpath) by calling the class with the new path segments
_INIT_PATHLIB = sys.version_info >= (3, 12)


class Path(BasePath):
    """ Extension of the base class Path from pathlib.
    
    :param expand: expand user's path
    :param create: create the directory if it doesn't exist
    :param touch:  create the file if it doesn't exist (mutually exclusive with 'create')
    """
    if not _INIT_PATHLIB:
        _flavour = type(BasePath())._flavour  # before Python 3.12, a subclass of pathlib.Path needs the OS flavour
    
    def __new__(cls, *parts, **kwargs):
        expand = kwargs.pop("expand", False)
        create = kwargs.pop("create", False)
        touch  = kwargs.pop("touch", False)
        if create and touch:
            raise ValueError("Conflicting options ; 'create' creates a folder while 'touch' creates a file")
        if expand:
            parts = (str(BasePath(*parts).expanduser().absolute()), )
        p = cls._new(*parts)
        if (create or touch) and not p.exists():
            if create:
                p.mkdir(parents=True)
            elif touch:
                p.touch()
        return p
    
    if _INIT_PATHLIB:
        def __init__(self, *args, **kwargs):
            """ Do nothing, as the instance is initialized by __new__, where the subclasses already use it (and as
                 __init__ receives the keyword-arguments of the subclasses). """
            pass
        
        def with_segments(self, *segments):
            """ Make a derived path of the same class without calling its __new__, whose arguments may differ (e.g.
                 ConfigPath), like pathlib did before Python 3.12. """
            return type(self)._new(*segments)
    
    @classmethod
    def _new(cls, *parts):
        """ Make an initialized instance of the class from path segments, without calling cls.__new__. """
        if _INIT_PATHLIB:
            p = object.__new__(cls)
            BasePath.__init__(p, *parts)
            return p
        return BasePath.__new__(cls, *parts)
    
    @property
    def basename(self):
        """ Dummy alias for name attribute. """
        return self.name
    
    @property
    def bytes(self):
        """ Get file's content as bytes. """
        with self.open('rb') as f:
            return f.read()
    
    @property
    def child(self):
        """ Get the child path relative to self's one. """
        return Path(*self.parts[1:])
    
    @property
    def dirname(self):
        """ Get the directory name. """
        return self if self.is_dir() else self.parent
    
    @property
    def extension(self):
        """ Get the extension based on the stem and suffix. """
        return self.suffix
    
    @property
    def filename(self):
        """ Get the file name, without the complete path. """
        return self.basename
    
    @property
    def mime_type(self):
        """ Get the MIME type of the current Path object. """
        return guess_type(str(self))[0]
    
    @property
    def permissions(self):
        """ Get the permissions of the current Path object. """
        return os.stat(str(self)).st_mode
    
    @property
    def size(self):
        """ Get path's size. """
        if self.is_file() or self.is_symlink():
            return self.stat().st_size
        elif self.is_dir():
            s = 4096  # include the size of the directory itself
            for root, dirs, files in os.walk(str(self)):
                s += 4096 * len(dirs)
                for f in files:
                    s += os.stat(str(Path(root).joinpath(f))).st_size
            return s
    
    @property
    def stem(self):
        """ Stem also handling some common double extensions. """
        try:
            return DOUBLE_EXT.search(self.basename).group(1)
        except AttributeError:
            return super().stem
    
    @property
    def suffix(self):
        """ Suffix also handling some common double extensions. """
        try:
            return DOUBLE_EXT.search(self.basename).group(2)
        except AttributeError:
            return super().suffix
    
    @property
    def text(self):
        """ Get file's content as a string. """
        return self.read_text()
    
    def __add_text(self, data, mode='w', encoding=None, errors=None):
        """ Allows to write/append text to the file. """
        if not isinstance(data, str):
            raise TypeError(f"data must be str, not {data.__class__.__name__}")
        with self.open(mode=mode, encoding=encoding, errors=errors) as f:
            return f.write(str(data))
    
    def append_bytes(self, data):
        """ Allows to append bytes to the file, as only write_bytes is available in pathlib, overwriting the former
             bytes at each write. """
        with self.open(mode='ab') as f:
            return f.write(memoryview(data))
    
    def append_line(self, line):
        """ Shortcut for appending a single line (text with newline). """
        self.append_text(["\n", ""][self.size == 0] + line)
    
    def append_lines(self, *lines):
        """ Shortcut for appending a bunch of lines. """
        for line in lines:
            self.append_line(line)
    
    def append_text(self, text, encoding=None, errors=None):
        """ Allows to append text to the file, as only write_text is available in pathlib, overwriting the former text
             at each write. """
        return self.__add_text(text, 'a', encoding, errors)
    
    def choice(self, *filetypes):
        """ Return a random file from the current directory. """
        if not self.is_dir():
            return self
        filetypes = list(filetypes)
        while len(filetypes) > 0:
            filetype = random.choice(filetypes)
            filetypes.remove(filetype)
            l = list(self.iterfiles(filetype, filename_only=True))
            if len(l) > 0:
                return self.joinpath(random.choice(l))
    
    def copy(self, new_path, **kwargs):
        """ Copy this folder or file to the given destination. """
        try:
            copytree(str(self), str(new_path), **kwargs)
        except OSError as e:
            if e.errno == errno.ENOTDIR:
                (copy2 if kwargs.pop('metadata', True) else copy)(str(self), str(new_path), **kwargs)
            else:
                return self
        return self.__class__(new_path)
    
    def expanduser(self):
        """ Fixed expanduser() method. """
        return Path(os.path.expanduser(str(self)))
    
    def find(self, name=None, regex=False):
        """ Find a folder or file from the current path. """
        if name is None:
            f = lambda p: True
        elif not regex:
            if "*" not in name:
                f = lambda p: p.basename == name
            else:
                r = "^{}$".format(name.replace(".", "\\.").replace("?", "\\?").replace("-", "\\-").replace("+", "\\+")
                                      .replace("[", "\\[").replace("]", "\\]").replace("(", "\\(").replace(")", "\\)")
                                      .replace("{", "\\{").replace("}", "\\}").replace("*", ".*"))
                f = lambda p: re.search(r, p.basename) is not None
        else:
            f = lambda p: re.search(name, p.basename) is not None
        for item in self.walk(filter_func=f):
            yield item
    
    def generate(self, prefix="", suffix="", length=8, alphabet="0123456789abcdef"):
        """ Generate a random folder name. """
        # simply return self if it exists and it is not a directory
        if self.exists() and not self.is_dir():
            return self
        # ensure this is a newly generated path
        while True:
            new = self.joinpath(str(prefix) + "".join(random.choice(alphabet) for i in range(length)) + str(suffix))
            if not new.exists():
                return new
    rand_folder_name = generate
    
    def is_executable(self):
        """ Check if the path can be executed. """
        return os.access(str(self.expanduser().absolute()), os.X_OK)
    
    def is_in_path_env_var(self):
        """ Check if the current path is in the PATH environment variable. """
        return (self.dirname if self.is_file() else self).expanduser().absolute() in \
               [Path(p, expand=True) for p in os.environ['PATH'].split(os.pathsep)]
    
    def is_hidden(self):
        """ Check if the current path is hidden. """
        if DARWIN:
            fnd = importlib.import_module("Foundation")
            u, f = fnd.NSURL.fileURLWithPath_(str(self)), fnd.NSURLIsHiddenKey
            return u.getResourceValue_forKey_error_(None, f, None)[1]
        elif LINUX:
            return self.stem.startswith(".")
        elif WINDOWS:
            from stat import FILE_ATTRIBUTE_HIDDEN, FILE_ATTRIBUTE_SYSTEM
            return bool(self.stat().st_file_attributes & (FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM))
        raise NotImplementedError("Cannot check for the hidden status on this platform")
    
    def is_samepath(self, otherpath):
        """ Check if both paths have the same parts. """
        return self.absolute().parts == Path(otherpath).absolute().parts
    
    def is_under(self, parentpath, error=False):
        """ Check if the path is under a parent path. """
        p = Path(parentpath).absolute()
        if not p.exists():
            if error:
                raise OSError("Path to be compared does not exist")
            else:
                return False
        if not p.is_dir():
            p = Path(p.dirname)
        return p in self.absolute().parents
    
    def is_readable(self):
        """ Check if the path can be read. """
        return os.access(str(self.expanduser().absolute()), os.R_OK)
    
    def is_writable(self):
        """ Check if the path can be written. """
        return os.access(str(self.expanduser().absolute()), os.W_OK)
    
    def iterfiles(self, filetype=None, filename_only=False, relative=False):
        """ List all files from the current directory. """
        for i in self.iterdir():
            if i.is_file() and (filetype is None or i.suffix == filetype):
                yield i.filename if filename_only else i.relative_to(self) if relative else i
    
    def iterpubdir(self):
        """ List all visible subdirectories from the current directory. """
        for i in self.iterdir():
            if i.is_dir() and not i.is_hidden():
                yield i
    
    def listdir(self, filter_func=lambda p: True, sort=True):
        """ List the current path using the given filter. """
        try:
            l = os.listdir(str(self))
        except OSError:
            return
        if sort:
            l = sorted(l)
        for item in l:
            item = self.joinpath(item)
            if filter_func(item):
                yield item
    
    def read_lines(self, encoding=None, errors=None, reverse=False, blocksize=16):
        """ Extra method for reading a file as lines. """
        def dec(l):
            l = l.rstrip(b"\r") if WINDOWS else l
            return l if encoding is None else l.decode(encoding=encoding, errors=errors or "strict")
        with self.open('rb') as f:
            if reverse:
                buff, first, pos = b"", True, blocksize
                while True:
                    try:
                        f.seek(-pos, 2)
                    except OSError:
                        f.seek(0)
                        blocksize = self.size % blocksize
                        break
                    finally:
                        data = f.read(blocksize)
                        buff = data + buff
                        if first:
                            buff = buff.rstrip(b"\n")
                            first = False
                        lines = buff.split(b"\n")
                        if len(lines) > 1:
                            buff = b"\n".join(lines[:-1])
                            yield dec(lines[-1])
                    pos += blocksize
                if buff:
                    yield dec(buff)
            else:
                for l in f:
                    yield dec(l.rstrip(b"\n"))
    
    def reset(self):
        """ Ensure the file exists and is empty. """
        with self.open('w') as f:
            pass
    
    def remove(self, error=True):
        """ Extension for removing a directory or a file. """
        try:
            rmtree(str(self)) if self.is_dir() else os.remove(str(self))
        except OSError:
            if error:
                raise
    
    def walk(self, breadthfirst=True, filter_func=lambda p: True, sort=True, base_cls=True, relative=False):
        """ Walk the current path for directories and files using os.listdir(), breadth-first or depth-first, sorted or
             not, based on a filter function. """
        rel = lambda i: i.relative_to(self) if relative else i
        out = lambda i: Path(str(i)) if base_cls else i
        if breadthfirst:
            for item in self.listdir(lambda p: not p.is_dir(), sort):
                if filter_func(item):
                    yield out(rel(item))
        for item in self.listdir(lambda p: p.is_dir(), sort):
            if self.is_symlink() and self.resolve() == self.parent:
                continue  # e.g.: /usr/bin/X11 -> /usr/bin
            if breadthfirst and filter_func(item):
                yield out(rel(item))
            for subitem in item.walk(breadthfirst, filter_func, sort, base_cls):
                yield out(rel(subitem))
            if not breadthfirst and filter_func(item):
                yield out(rel(item))
        if not breadthfirst:
            for item in self.listdir(lambda p: not p.is_dir(), sort):
                if filter_func(item):
                    yield out(rel(item))
    

class ConfigPath(Path):
    """ Extension of the class Path for handling a configuration path under user's home folder.
    
    :param app:  application name for naming the config file or folder
    :param file: whether the target should be a config file or folder
    """
    def __new__(cls, app, **kwargs):
        isfile = kwargs.pop('file', False)
        kwargs['create'] = not isfile
        kwargs["expand"] = True
        path = os.path.join(os.environ['LOCALAPPDATA'], [app, app + ".conf"][isfile]) if WINDOWS else \
               os.path.join("Library", "Application Support", [app, app + ".conf"][isfile]) if DARWIN else \
               [os.path.join(".config", app.lower()), "." + app.lower() + ".conf"][isfile]
        self = super().__new__(cls, os.path.join("~", path), **kwargs)
        self._isfile = isfile
        return self


class CredentialsPath(Path):
    """ Extension of the class Path for handling a path to a file containing credentials.
    
    Note: Beware that this does not handle any security (no obfuscation, hashing or encryption) ; so, any secret entered
           in an instance will remain in memory until this is freed.
    
    :param id:     identifier
    :param secret: secret
    """
    def __new__(cls, *parts, **kwargs):
        kwargs['create'], kwargs['expand'] = False, True
        self = super().__new__(cls, *parts, **kwargs)
        if self.exists() and self.is_dir():
            self = self.joinpath("creds.txt")
        self.dirname.mkdir(exist_ok=True)
        self.id = kwargs.get("id") or ""
        self.secret = kwargs.get("secret") or ""
        d = kwargs.get("delimiter") or ":"
        self.save(d) if self.id != "" and self.secret != "" else self.load(d)
        return self
    
    def ask(self, id="Username:", secret="Password:"):
        """ This method allows to ask for credentials.
        
        :param id:     prompt message or (prompt message, validation pattern)
        :param secret: prompt message or (prompt message, validation pattern) or (prompt message, policy dictionary)
        """
        if is_str(id):
            id_prompt, id_pattern = id, None
        elif is_list(id) and len(id) == 2:
            id_prompt, id_pattern = id
        else:
            raise ValueError("Bad identifier ; should be either the prompt message or a 2-tuple with the prompt message"
                             " and the validation pattern")
        id_alias = id_prompt.rstrip(": ").lower().replace(" ", "_")
        if is_str(secret):
            sec_prompt, sec_pattern = secret, None
        elif is_list(secret) and len(secret) == 2:
            sec_prompt, sec_pattern = secret
        else:
            raise ValueError("Bad secret ; should be either the prompt message, a 2-tuple with the prompt message"
                             " and the validation pattern or a 2-tuple with the prompt message and a policy")
        sec_alias = sec_prompt.rstrip(": ").lower().replace(" ", "_")
        self.id = ""
        # too expensive to load the underlying packages ; import only when .ask(...) is called
        from .inputs import user_input
        while self.id == "":
            self.id = user_input(id_prompt, required=True)
            if id_pattern and not re.search(id_pattern, self.id):
                raise ValueError(f"Bad {id_alias}")
        self.secret = ""
        try:
            self.secret = (getpass if is_dict(sec_pattern) else getrepass)(sec_prompt, None, sec_pattern).strip()
        except ValueError as e:
            d = "\n- "
            raise e(f"Non-compliant {sec_alias}:{d}{d.join(e.errors)}") if hasattr(e, "errors") else e
    
    def load(self, delimiter=":"):
        """ This loads credentials from the path taking a delimiter (default: ":") into account. """
        if not self.exists():
            return
        c = self.read_text().strip()
        if c == "":
            return
        try:
            self.id, self.secret = c.split(delimiter)
        except ValueError:
            raise ValueError(f"Bad delimiter '{delimiter}' ; it shall be a character not present in the identifier or "
                              "secret")
    
    def save(self, delimiter=":"):
        """ This saves the defined credentials to the path taking a delimiter (default: ":") into account. """
        if self.id == "" and self.secret == "":
            return
        self.touch(0o600)
        if delimiter in self.id or delimiter in self.secret:
            raise ValueError(f"Bad delimiter '{delimiter}' ; it shall be a character not present in the identifier or "
                              "secret")
        self.write_text(f"{self.id}{delimiter}{self.secret}")


class MirrorPath(Path):
    """ Extension of the class Path for handling a folder that can mirror another one using symbolic links.
    
    :param destination: destination folder where the structure is mirrored
    :param source:      source folder from which the structure is mirrored
    """
    def __new__(cls, destination, source=None, **kwargs):
        self = super().__new__(cls, destination, **kwargs)
        if source is not None:
            self.mirror(source)
        return self
    
    def mirror(self, source):
        """ Mirror the source item. """
        self._linked, self._mirrored = False, []
        source = Path(source)
        # an existing item (including a broken symbolic link) is left as is
        if not self.exists() and not self.is_symlink():
            self.symlink_to(str(source.absolute()), source.is_dir())
            self._linked = True
        elif not self.is_symlink() and self.is_dir() and source.is_dir():
            for item in os.listdir(str(source)):
                dst, src = self.joinpath(item), source.joinpath(item)
                self._mirrored.append(MirrorPath(dst, src))
    
    def unmirror(self):
        """ Perform the reverse operation of mirror, only removing the symbolic links that mirror created. """
        mirrored = getattr(self, "_mirrored", [])
        while len(mirrored) > 0:
            mirrored.pop(0).unmirror()
        if getattr(self, "_linked", False) and self.is_symlink():
            self.unlink()
            self._linked = False


class ProjectPath(Path):
    def __new__(cls, root=".", structure=None, **kwargs):
        self = super().__new__(cls, root, **kwargs)
        # Windows gets the MIME types from its registry, which has another one for ZIP
        if self.mime_type in ["application/zip", "application/x-zip-compressed"]:
            self.is_archive = True
        elif self.is_file():
            raise ValueError("Bad project archive file ; should be ZIP")
        else:
            self.is_archive = False
            structure = structure or {}
            self.create(structure, root)
        return self
    
    def archive(self, path=None, password=None, ask=False, remove=True, **kwargs):
        """ This method compresses the content of the given source path into the given archive as the destination
             path, eventually given a password.

        :param path:     path to the project folder to be archived
        :param password: password string to be passed
        :param ask:      whether a password should be asked or not
        :param remove:   remove after compression
        """
        if self.is_archive:
            raise ValueError("Already an archive")
        password = getpass() if ask else password
        dst = Path(path or (str(self) + ".zip"))
        # with a password, the archive is encrypted with AES (WinZip AE-2), which 7-Zip and recent unzip tools support
        from pyzipper import AESZipFile, WZ_AES, ZIP_DEFLATED
        with AESZipFile(str(dst), 'w', compression=ZIP_DEFLATED, compresslevel=9,
                        encryption=WZ_AES if password else None) as z:
            if password:
                z.setpassword(password.encode())
            for f in self.walk(filter_func=lambda p: p.is_file()):
                z.write(str(f), f.relative_to(self).as_posix())
        if remove:
            self.remove()
        return ProjectPath(dst)
    
    def create(cls, structure, root="."):
        p = Path(root, create=True)
        for k, v in structure.items():
            sp = p.joinpath(k)
            if isinstance(v, dict):
                cls.create(v, sp)
            elif v is None:
                sp.touch()
            else:
                sp.write_text(str(v))
    
    def load(self, path=None, password=None, ask=False, remove=True, **kwargs):
        """ This method decompresses the given archive, eventually given a password.

        :param path:     path to the archive to be extracted
        :param password: password string to be passed
        :param ask:      whether a password should be asked or not
        :param remove:   remove after decompression
        """
        if not self.is_archive:
            raise ValueError("Not an archive")
        password = getpass() if ask else password
        dst = Path(path or str(self.dirname.joinpath(self.stem)), create=True)
        # reads archives encrypted with AES or with the legacy ZipCrypto ; like zipfile, extractall() removes the
        #  absolute and parent ("..") components of the member names, so that nothing is extracted outside dst
        from pyzipper import AESZipFile
        with AESZipFile(str(self)) as z:
            if password:
                z.setpassword(password.encode())
            z.extractall(str(dst))
        if remove:
            self.remove()
        return ProjectPath(dst)
    
    def search(self, pattern):
        """ Walk the project folder for a given pattern. """
        matches = {}
        for p in self.walk(filter_func=lambda p: p.is_file()):
            current_cls, line_number = None, None
            try:
                with p.open() as f:
                    for i, l in enumerate(f):
                        # the class name ends before the bases or the colon (a class may have no base)
                        if (m := re.match(r"\s*class\s+(\w+)", l)):
                            current_cls = m.group(1)
                        if "def " in l:
                            line_number = str(i + 1)
                        match = re.search(pattern, l)
                        if match:
                            m = str(Path(p))
                            if current_cls is not None:
                                m += ":" + current_cls
                            m += ":" + (line_number or str(i + 1))
                            try:
                                matches[m] = match.group(1)
                            except IndexError:
                                matches[m] = l
            except UnicodeDecodeError:
                pass
        return matches
    
    @property
    def fixme(self):
        """ Walk the folder for FIXME statements. """
        return self.search(r"#\s?FIXME:\s+(.*)$")
    
    @property
    def todo(self):
        """ Walk the folder for TODO statements. """
        return self.search(r"#\s?TODO:\s+(.*)$")


class PythonPath(Path):
    """ Path extension for handling the dynamic import of Python modules. """
    def __init__(self, path, remove_cache=False, ignore_main=True):
        super().__init__()
        if remove_cache:
            for p in self.walk(filter_func=lambda x: x.is_dir() and x.basename == "__pycache__"):
                p.remove(False)
        if self.is_dir():
            self.modules, _cached = [], []
            for e in [".pyc", ".py"]:
                for p in self.walk(filter_func=lambda x: x.extension == e, base_cls=False):
                    if not p.is_file() or str(p.absolute()) in _cached:
                        continue
                    if e == ".pyc" and p.absolute().dirname.parts[-1] == "__pycache__":
                        parts = p.filename.split(".")
                        if len(parts) == 3 and re.match(r".?python\-?[23]\d", parts[-2]):
                            _cached.append(str(p.absolute().dirname.parent.joinpath(f"{parts[0]}.py")))
                    p = PythonPath(p)
                    if p.loaded:
                        self.modules.append(p.module)
        else:
            self.loaded = False
            name = self.dirname.stem if self.stem == "__init__" else self.stem
            if self.extension in [".py", ".pyc"]:
                try:
                    loader_cls = ["SourcelessFileLoader", "SourceFileLoader"][self.extension == ".py"]
                    loader = getattr(importlib.machinery, loader_cls)(name, str(self))
                    spec = importlib.util.spec_from_file_location(name, str(self), loader=loader)
                    self.module = importlib.util.module_from_spec(spec)
                    sys.modules[self.module.__name__] = self.module
                    if self.extension == ".py" and ignore_main:
                        from ast import parse, Compare, Constant, Eq, If, Name
                        from types import ModuleType
                        with self.open('r', encoding="utf-8") as f:
                            source = f.read()
                        tree = parse(source, filename=str(self))
                        filtered_body = []
                        for node in tree.body:
                            if isinstance(node, If):
                                test = node.test
                                if isinstance(test, Compare) and isinstance(test.left, Name) and \
                                   test.left.id == "__name__" and any(isinstance(op, Eq) for op in test.ops) and \
                                   any(isinstance(comp, Constant) and \
                                   comp.value == "__main__" for comp in test.comparators):
                                    continue  # skip this `if __name__ == '__main__':` block
                            filtered_body.append(node)
                        tree.body = filtered_body
                        code = compile(tree, str(self), "exec")
                        exec(code, self.module.__dict__)
                    else:
                        loader.exec_module(self.module)
                    self.loaded = True
                except (ImportError, NameError, SyntaxError, ValueError):
                    raise
    
    @property
    def classes(self):
        if hasattr(self, "module"):
            modules = [self.module]
        elif hasattr(self, "modules"):
            modules = self.modules
        else:
            return
        l = []
        for m in modules:
            for n in dir(m):
                c = getattr(m, n)
                try:
                    issubclass(c, c)
                    l.append(c)
                except TypeError:
                    pass
        return l
    
    def get_classes(self, *base_cls):
        """ Yield a list of all subclasses inheriting from the given class from the Python module. """
        if len(base_cls) == 0:
            base_cls = (object, )
        for c in self.classes or []:
            if issubclass(c, base_cls) and c not in base_cls:
                yield c
    
    def has_baseclass(self, base_cls):
        """ Check if the Python module has the given base class. """
        return self.has_class(base_cls, False)
    
    def has_class(self, cls, self_cls=True):
        """ Check if the Python module has the given class. """
        for c in self.classes or []:
            if issubclass(c, cls) and (self_cls or c is not cls):
                return True
        return False


class TempPath(Path):
    """ Extension of the class Path for handling a temporary path.
    
    :param prefix:   prefix for the temporary folder name
    :param suffix:   suffix for the temporary folder name
    :param length:   length for the folder name (if 0, do not generate a folder name, e.g. keeping /tmp)
    :param alphabet: character set to be used for generating the folder name
    """
    def __new__(cls, *parts, **kwargs):
        kwargs["create"] = True   # force creation
        kwargs["expand"] = False  # expansion is not necessary
        p = Path(gettempdir())
        if len(parts) == 0:
            kw = {}
            kw["prefix"]   = kwargs.pop("prefix", "")
            kw["suffix"]   = kwargs.pop("suffix", "")
            kw["length"]   = kwargs.pop("length", 0)
            kw["alphabet"] = kwargs.pop("alphabet", "0123456789abcdef")
            if kw["length"] > 0:
                return super().__new__(cls, p.generate(**kw), **kwargs)
            return super().__new__(cls, p, **kwargs)
        else:
            sp = p.joinpath(*parts)
            if sp.is_under(p):
                return super().__new__(cls, sp, **kwargs)
            raise ValueError("The given path shall be under '{}'".format(p))
    
    def tempdir(self, dirname=None, **kwargs):
        """ Create and return a TempPath subdirectory instance. """
        return TempPath(self.generate(**kwargs) if dirname is None else self.joinpath(dirname))
    
    def tempfile(self, filename=None, **kwargs):
        """ Instantiate a NamedTemporaryFile or use an existing file in the TempPath and return it as a Path object. """
        return Path(TempFile(dir=str(self), **kwargs).name if filename is None else self.joinpath(filename))

