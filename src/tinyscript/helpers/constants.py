"""Common constants.

"""
import sys
from getpass import getuser
from locale import getlocale
from platform import system


__all__ = __features__ = ["DARWIN", "LINUX", "WINDOWS"]
DARWIN  = system() == "Darwin"
LINUX   = system() == "Linux"
WINDOWS = system() == "Windows"

__all__ += ["ADMIN", "USER"]
USER = getuser()
ADMIN = USER == ["root", "Administrator"][WINDOWS]

__all__ += ["ENCODING", "LANGUAGE"]
LANGUAGE, ENCODING = getlocale()

__all__ += ["IPYTHON", "JUPYTER", "PYPY", "TTY"]
PYPY    = hasattr(sys, "pypy_version_info")
TTY     = sys.stdout.isatty()
try:
    __IPYTHON__
    IPYTHON = JUPYTER = True
except NameError:
    IPYTHON = JUPYTER = False

