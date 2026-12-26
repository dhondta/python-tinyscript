"""File type identification, calling libmagic (the library of the 'file' command) directly.

"""
import os
import sys
from functools import lru_cache
from threading import Lock


__all__ = ["magic"]


MAGIC_MIME_TYPE = 0x10
NAMES = {
    'darwin': ["/opt/homebrew/lib/libmagic.dylib", "/usr/local/lib/libmagic.dylib", "/opt/local/lib/libmagic.dylib"],
    'linux':  ["libmagic.so.1"],
    'win32':  ["libmagic-1.dll", "magic1.dll", "cygmagic-1.dll", "libmagic.dll"],
}
_lock = Lock()  # libmagic cookies cannot be used by several threads at the same time


@lru_cache(maxsize=None)
def _load_library():
    from ctypes import c_char_p, c_int, c_void_p, CDLL
    from ctypes.util import find_library
    # other platforms (e.g. BSD) use the same name as Linux
    for name in [find_library("magic")] + NAMES.get(sys.platform, NAMES['linux']):
        try:
            lib = CDLL(name) if name else None
        except OSError:
            continue
        if lib:
            lib.magic_open.argtypes, lib.magic_open.restype = [c_int], c_void_p
            lib.magic_load.argtypes, lib.magic_load.restype = [c_void_p, c_char_p], c_int
            lib.magic_file.argtypes, lib.magic_file.restype = [c_void_p, c_char_p], c_char_p
            lib.magic_error.argtypes, lib.magic_error.restype = [c_void_p], c_char_p
            return lib
    raise ImportError("libmagic is not installed (e.g. package libmagic1 on Debian/Ubuntu, libmagic with Homebrew)")


@lru_cache(maxsize=None)
def _load_cookie(flags):
    """ Get a libmagic handle with its database loaded ; it is kept until the end as loading is slow. """
    lib = _load_library()
    cookie = lib.magic_open(flags)
    if not cookie:
        raise OSError("Could not initialize libmagic")
    if lib.magic_load(cookie, None) != 0:
        raise OSError(f"Could not load the database of libmagic: {(lib.magic_error(cookie) or b'').decode()}")
    return cookie


def magic(path, mime=False):
    """ Get the type of a file from its content.
    
    :param path: path to the file
    :param mime: get the MIME type instead of the description
    """
    with open(path, 'rb'):  # raise the right exception if the file cannot be read
        pass
    with _lock:
        lib, cookie = _load_library(), _load_cookie(MAGIC_MIME_TYPE if mime else 0)
        result = lib.magic_file(cookie, os.fsencode(path))
        if result is None:
            raise OSError(f"Could not identify '{path}': {(lib.magic_error(cookie) or b'').decode(errors='replace')}")
        return result.decode("utf-8", "replace")
