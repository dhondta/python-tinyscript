"""Timeout-related functions.

"""
from functools import wraps
from time import monotonic

from .constants import WINDOWS
from ..preimports import signal


__all__ = __features__ = ["timeout", "Timeout"]


class Timeout:
    """ Timeout context manager, relying on SIGALRM (hence only usable in the main thread and not on Windows).
    
        :param seconds: number of seconds before raising the timeout (can be a float)
        :param message: custom message to be displayed
        :param stop:    whether the execution must be stopped in case of timeout (i.e. TimeoutError is raised) ; if
                         False, the block is simply interrupted
    """
    def __init__(self, seconds=10, message=None, stop=False):
        self.message = message
        self.seconds = seconds
        self.stop = stop
    
    def __enter__(self):
        if WINDOWS:
            raise NotImplementedError("signal.SIGALRM does not exist in Windows")
        # keep the previous handler and timer, so that they can be restored (e.g. with nested timeouts)
        self._handler_bak = signal.signal(signal.SIGALRM, self._handler)
        self._timer_bak, self._start = signal.setitimer(signal.ITIMER_REAL, self.seconds), monotonic()
        return self
    
    def __exit__(self, exc_type, exc_value, exc_traceback):
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, self._handler_bak)
        remaining, interval = self._timer_bak
        if remaining > 0:
            # the outer timer goes on with the time left (or fires right away if it expired meanwhile)
            signal.setitimer(signal.ITIMER_REAL, max(remaining - (monotonic() - self._start), 1e-6), interval)
        # only suppress the timeout of this context manager, never other exceptions
        return not self.stop and exc_type is TimeoutError and getattr(exc_value, "timeout", None) is self
    
    def _handler(self, signum, frame):
        e = TimeoutError(self.message or "Execution timeout")
        e.timeout = self
        raise e


def timeout(seconds=10, message=None, stop=False):
    """ Decorator for applying the Timeout context manager to a function. """
    def _wrapper1(f):
        @wraps(f)
        def _wrapper2(*a, **kw):
            with Timeout(seconds, message, stop):
                return f(*a, **kw)
        return _wrapper2
    return _wrapper1
