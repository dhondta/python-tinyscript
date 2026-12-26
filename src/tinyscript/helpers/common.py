"""Common utility functions.

"""
import builtins
from string import printable
from urllib.parse import urlparse, parse_qs as urlparse_query

from .constants import WINDOWS


__all__ = __features__ = ["dateparse", "human_readable_size", "is_admin", "set_exception", "strings",
                          "strings_from_file", "urlparse", "urlparse_query", "xor", "xor_file", "withrepr", "zeropad"]
# these are exported in the global scope by "from tinyscript import *", not in the 'ts' namespace
__all__ = __features__ + ["b", "ensure_str", "reduce"]


def b(s):
    """ Convert a string to bytes (Latin-1, else UTF-8) ; other objects are returned as is. """
    for encoding in ["latin-1", "utf-8"]:
        try:
            return s.encode(encoding)
        except (AttributeError, UnicodeEncodeError):
            pass
    return s


def ensure_str(s, encoding='utf-8', errors='strict'):
    """ Convert bytes to a string (with the given encoding, else Latin-1) ; a string is returned as is. """
    if isinstance(s, bytes):
        try:
            return s.decode(encoding, errors)
        except (UnicodeDecodeError, LookupError):
            return s.decode("latin-1")
    elif not isinstance(s, str):
        raise TypeError("not expecting type '%s'" % type(s))
    return s


_initial_missing = object()

def reduce(function, sequence, initial=_initial_missing, stop=None):
    """ Similar to functools.reduce, but with a stop condition.
    reduce(function, sequence[, initial, stop]) -> value """
    it = iter(sequence)
    try:
        value = next(it) if initial is _initial_missing else initial
    except StopIteration:
        raise TypeError("reduce() of empty sequence with no initial value") from None
    for element in it:
        v = function(value, element)
        if stop and stop(v):
            break
        value = v
    return value


def human_readable_size(size, precision=0, sep=" "):
    """ Convert size in bytes to a more readable form. """
    if not isinstance(size, (int, float)):
        raise ValueError("Bad size")
    if size < 0:
        raise ValueError("Size cannot be negative")
    i, units = 0, ["B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB"]
    while size >= 1024 and i < len(units) - 1:
        i += 1
        size /= 1024.0
    return f"{size:.{precision}f}{sep}{units[i]}"


def is_admin():
    """ Check if the user running the script is admin. """
    lazy_load_module("ctypes")
    try:
        if WINDOWS:
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        from os import geteuid
        return geteuid() == 0
    except (AttributeError, ImportError):
        raise NotImplementedError("Admin check is not implemented for this operating system.")


def __init_dp():
    from dateparser import parse
    return parse
lazy_load_object("dateparse", __init_dp)


class range2object:
    """ Class for making a range of floats (alternative to the native range() function). """
    def __init__(self, *args):
        l = len(args)
        if l == 0:
            raise TypeError("range2 expected 1 argument, got 0")
        elif l == 1:
            self.start, self.stop, self.step = 0., float(args[0]), 1.
        elif l == 2:
            self.start, self.stop, self.step = float(args[0]), float(args[1]), 1.
        elif l == 3:
            self.start, self.stop, self.step = list(map(float, args))
        else:
            raise TypeError(f"range2 expected at most 3 arguments, got {l}")
    
    def __iter__(self):
        n_rnd, cursor = max(len(str(f).split(".")[1]) for f in [self.start, self.stop, self.step]), self.start
        while cursor < [1, -1][self.step < 0] * self.stop:
            yield cursor
            cursor = round(cursor + self.step, n_rnd)
    
    def __len__(self):
        i = -1  # need to be initialized for the case when e.g. step is negative while start-stop grows positive
        for i, _ in enumerate(self):
            pass
        return i + 1
    
    def __repr__(self):
        v = [[self.start, self.stop], [self.start, self.stop, self.step]][self.step != 1.]
        return f"range({', '.join(map(str, v))})"
    
    def count(self, value):
        """ return number of occurrences of value """
        n = 0
        for x in self:
            if value == x:
                n += 1
        return n
    
    def index(self, value):
        """ return index of value """
        for i, x in enumerate(self):
            if value == x:
                return i
        raise ValueError(f"{value} is not in range")
builtins.range2 = range2object


def set_exception(name, etype="ValueError"):
    """ Set a custom exception in the builtins. """
    if not hasattr(builtins, name):
        ns = {}
        exec(f"class {name}({etype}): __module__ = 'builtins'", {}, ns)
        setattr(builtins, name, ns[name])
set_exception("RequirementError", "ImportError")


def strings(data, minlen=4, alphabet=printable):
    """ Generator yielding strings according to a charset and a minimal length from a given string buffer.

    :param data:     input data
    :param minlen:   minimal length of strings to be considered
    :param alphabet: valid charset for the strings
    """
    result = ""
    for c in b(data):
        if c in b(alphabet):
            result += chr(c)
            continue
        if len(result) >= minlen:
            yield result
        result = ""
    if len(result) >= minlen:
        yield result


def strings_from_file(filename, minlen=4, alphabet=printable, offset=0):
    """ Generator yielding strings according to a charset and a minimal length from a given file.
    
    :param filename: input file
    :param minlen:   minimal length of strings to be considered
    :param alphabet: valid charset for the strings
    :param offset:   start offset in the input file
    """
    with open(filename, 'rb') as f:
        f.seek(offset)
        result = ""
        while True:
            data = f.read(max(1024, 2 * minlen))
            if not data:
                break
            for c in data:
                if c in b(alphabet):
                    result += chr(c)
                    continue
                if len(result) >= minlen:
                    yield result
                result = ""
        if len(result) >= minlen:
            yield result


def xor(str1, str2, offset=0):
    """ Function for XORing two strings of different length. Either the first or the second string can be longer.

    :param str1:   first string, with length L1
    :param str2:   second string, with length L2
    :param offset: ASCII offset to be applied on each resulting character
    """
    from itertools import cycle
    convert = isinstance(str1[0], int) or isinstance(str2[0], int)
    r = b("") if convert else ""
    for c1, c2 in zip(cycle(str1) if len(str1) < len(str2) else str1, cycle(str2) if len(str2) < len(str1) else str2):
        c1 = c1 if isinstance(c1, int) else ord(c1)
        c2 = c2 if isinstance(c2, int) else ord(c2)
        c = chr(((c1 ^ c2) + offset) % 256)
        r += b(c) if convert else c
    return r


def xor_file(filename, key, offset=0):
    """ Function for XORing a file with a given key.

    :param filename: input file
    :param key:      XOR key
    :param offset:   start offset in the input file
    """
    with open(filename, 'rb+') as f:
        cursor, l = offset, len(key)
        f.seek(cursor)
        while True:
            data = f.read(l)
            if not data:
                break
            f.seek(cursor)
            f.write(xor(data, b(key[:len(data)])))
            cursor += l


def zeropad(length, default="\x00"):
    """ Simple decorator to zero-pad the result of the input function regarding its output type.
    
    :param length: desired length
    
    Examples:
      zeropad(5)("ok")          => "ok\x00\x00\x00"
      zeropad(5)("011")         => "01100"
      zeropad(5)([0,1,1])       =>  [0,1,1,0,0]
      zeropad(5)(["0","1","1"]) =>  ["0","1","1","0","0"]
      
      @zeropad(5)
      def test(...):
          ... # e.g. return "ok" => "ok\x00\x00\x00"
    """
    from tinyscript.helpers import is_bin, is_function, is_list
    def _pad(v):
        l = len(v)
        if l == 0:
            return length * ([default] if is_list(v) else default)
        if l >= length:
            return v
        return v + (length - l) * (["\x00", "0"][l > 0 and is_bin(v)] if isinstance(v, str) else \
                                   [[["\x00", "0"][l > 0 and is_bin(v)]], [0]][l > 0 and isinstance(v[0], int)] \
                                   if is_list(v) else None)
    def _zeropad(f):
        if not is_function(f):
            return _pad(f)
        from functools import wraps
        @wraps(f)
        def _wrapper(*a, **kw):
            return _pad(f(*a, **kw))
        return _wrapper
    return _zeropad


# https://stackoverflow.com/questions/10875442/possible-to-change-a-functions-repr-in-python
class __reprwrapper:
    def __init__(self, repr, func):
        from functools import update_wrapper
        self._repr, self._func = repr, func
        update_wrapper(self, func)
    
    def __call__(self, *args, **kw):
        return self._func(*args, **kw)
    
    def __repr__(self):
        return self._repr(self._func)


def withrepr(func_repr):
    """ Decorator for modifying the representation of a function. """
    def _wrapper(f):
        return __reprwrapper(func_repr, f)
    return _wrapper

