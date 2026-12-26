"""Common execution functions and decorators.

"""
from functools import wraps
from queue import Queue
from subprocess import TimeoutExpired
from threading import Thread

from .common import b, ensure_str
from .constants import WINDOWS
from ..preimports import inspect, os, re, shlex, signal, subprocess, sys

lazy_load_module("multiprocessing")


__all__ = __features__ = ["apply", "execute", "execute_and_log", "execute_and_kill", "filter_bin", "process",
                          "processes_clean", "thread", "threads_clean"]


PROCESSES = []
THREADS   = []


def __set_cmd(cmd, **kwargs):
    sh = kwargs.get('shell', False)
    if isinstance(cmd, str):
        if not sh and not WINDOWS:  # Windows takes the command line as is (backslashes are not escape characters)
            cmd = shlex.split(cmd)
    elif isinstance(cmd, (list, tuple)):
        cmd = " ".join(cmd) if sh else [str(x) for x in cmd]
    else:
        cmd = str(cmd)
    return cmd


def apply(functions, args=(), kwargs={}):
    """ Shortcut to apply a list of functions to the given arguments and keyword-arguments. """
    return [f(*args, **kwargs) for f in functions]


def execute(cmd, **kwargs):
    """ Dummy wrapper for subprocess.Popen.

    :param cmd: command string
    """
    rc, to, rr = kwargs.pop('returncode', False), kwargs.pop('timeout', None), kwargs.pop('reraise', False)
    sh = kwargs.get('shell', False)
    if sh and not WINDOWS:
        kwargs['preexec_fn'] = os.setsid
    p = subprocess.Popen(__set_cmd(cmd, **kwargs), stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs)
    try:
        out, err = p.communicate(timeout=to)
    except TimeoutExpired:
        if sh and WINDOWS:  # there are no process groups like on Unix, hence kill the process tree of the shell
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        elif sh:
            try:
                os.killpg(p.pid, signal.SIGTERM)  # the shell leads its own process group (see setsid)
            except (PermissionError, ProcessLookupError):  # already exited (macOS raises the first one)
                pass
        p.terminate()
        out, err = p.communicate()
        if rr:
            raise TimeoutExpired(__set_cmd(cmd, shell=True), to)
    return (out, err, p.returncode) if rc else (out, err)


def execute_and_log(cmd, out_maxlen=256, silent=None, warn=None, **kwargs):
    """ Wrapper for subprocess.Popen, logging execution using the logger from kwargs or globals.

    :param cmd:        command string
    :param out_maxlen: convenience length limit for displaying the output of a command with logger.debug
    :param silent:     list of patterns for stderr lines to be silenced
    """
    logger, frame = kwargs.pop('logger', None), inspect.currentframe()
    while logger is None and frame is not None:
        logger = frame.f_globals.get('logger')
        frame = frame.f_back
    if logger is not None:
        logger.debug(cmd)
    out, err, retc = execute(cmd, returncode=True, **kwargs)
    if logger is not None:
        if out and len(out) < out_maxlen:
            logger.debug(ensure_str(out).strip())
        if err:
            err = ensure_str(err).strip()
            if all(re.search(pattern, err) is None for pattern in (silent or [])):
                if any(err.startswith(x) for x in ["WARNING ", "[WARNING] ", "(WARNING) ", "{WARNING} "]):
                    logger.warning(err.split(" ", 1)[1])
                else:
                    (logger.warning if any(re.search(p, err) is None for p in (warn or [])) else logger.error)(err)
    return out, err, retc


def execute_and_kill(cmd, patterns=None, **kwargs):
    """ Wrapper for subprocess.Popen, watching stderr for the given pattern for killing the process.

    :param cmd:      command string
    :param patterns: list of patterns for stderr lines to be watched for
    """
    def _read(pipe, queue):
        try:
            with pipe:
                for line in iter(pipe.readline, b""):
                    queue.put((pipe, line))
        finally:
            queue.put(None)
    
    bs, out, err = kwargs.pop('bufsize', 1), b"", b""
    patterns = [b(x) for x in (patterns or [])]
    p = subprocess.Popen(__set_cmd(cmd, **kwargs), stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=bs, **kwargs)
    q = Queue()
    Thread(target=_read, args=(p.stdout, q)).start()
    Thread(target=_read, args=(p.stderr, q)).start()
    br = False
    for _ in range(2):
        for src, l in iter(q.get, None):
            if src is p.stdout:
                out += l
            else:
                err += l
                if any(pat in l for pat in patterns):
                    p.kill()
                    br = True
                    break
        if br:
            break
    try:
        p.wait(1)  # the process can still be exiting while its outputs are already closed
    except TimeoutExpired:
        pass
    return out, err, p.returncode


def filter_bin(*binaries):
    """ Filter the input list of binaries' names.

    :param binaries: binary names
    :return:         filtered list of existing binaries
    """
    l = []
    for b in binaries:
        for p in os.environ['PATH'].split(os.path.pathsep):
            p = os.path.join(p, b)
            if os.path.exists(p) and os.access(p, os.X_OK):
                l.append(b)
    return l


def _run_wrapped(f, *args, **kwargs):
    """ Run the original function of a function decorated with process (in the new process). """
    return f.__wrapped__(*args, **kwargs)


def process(f):
    """ Decorator function for simply running the given function as a separate process.

    :param f: function to be run as a separate process
    """
    @wraps(f)
    def _wrapper(*args, **kwargs):
        target = f
        if multiprocessing.get_start_method() != "fork":
            # the target is pickled by its name (e.g. on macOS and Windows), which refers to the decorated function
            target, args = _run_wrapped, (_wrapper, ) + args
        p = multiprocessing.Process(target=target, args=args, kwargs=kwargs)
        p.start()
        PROCESSES.append(p)
        return p
    return _wrapper


def processes_clean(terminate=False, timeout=None):
    """ Utility function to clean up the list of processes. """
    global PROCESSES
    for p in PROCESSES:
        p.terminate() if terminate else p.join(timeout)
    PROCESSES = []


def thread(f):
    """ Decorator function for simply running the given function as a separate thread.

    :param f: function to be run as a separate thread
    """
    @wraps(f)
    def _wrapper(*args, **kwargs):
        t = Thread(target=f, args=args, kwargs=kwargs)
        t.start()
        THREADS.append(t)
        return t
    return _wrapper


def threads_clean(timeout=None):
    """ Utility function to clean up the list of threads. """
    global THREADS
    for t in THREADS:
        t.join(timeout)
    THREADS = []

