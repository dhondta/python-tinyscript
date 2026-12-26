"""Module for coloring log messages, providing the features that Tinyscript used from the 'coloredlogs' package.

This is based on coloredlogs and humanfriendly (Copyright (c) Peter Odding, MIT License ; see the NOTICE file).

"""
import logging
import logging.handlers
import os
import re
import sys


__all__ = ["install", "BasicFormatter", "ColoredFormatter"]

DEFAULT_LOG_LEVEL = logging.INFO
DEFAULT_LOG_FORMAT = "%(asctime)s %(hostname)s %(name)s[%(process)d] %(levelname)s %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
DEFAULT_SYSLOG_FORMAT = "%(programname)s[%(process)d]: %(levelname)s %(message)s"
DEFAULT_FIELD_STYLES = {
    'asctime':     {'color': "green"},
    'hostname':    {'color': "magenta"},
    'levelname':   {'color': "black", 'bold': True},
    'name':        {'color': "blue"},
    'programname': {'color': "cyan"},
    'username':    {'color': "yellow"},
}
DEFAULT_LEVEL_STYLES = {
    'critical': {'color': "red", 'bold': True},
    'debug':    {'color': "green"},
    'error':    {'color': "red"},
    'info':     {},
    'notice':   {'color': "magenta"},
    'spam':     {'color': "green", 'faint': True},
    'success':  {'color': "green", 'bold': True},
    'verbose':  {'color': "blue"},
    'warning':  {'color': "yellow"},
}

ALIASES = {'fatal': "critical", 'warn': "warning"}
COLORS = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
STYLES = {'bold': 1, 'faint': 2, 'italic': 3, 'underline': 4, 'inverse': 7, 'strike_through': 9}
FIELD = re.compile(r"%\((\w+)\)[#0 +-]*\d*(?:\.\d+)?[hlL]?[diouxXeEfFgGcrs%]")


def _normalize(styles):
    return {ALIASES.get(k.lower(), k.lower()): v for k, v in styles.items()}


def _style(text, **style):
    """ Apply a style to a text.
    
    :param color/background: color name, number (256-color palette) or (red, green, blue)
    :param bright:           whether named colors are bright
    :param [style]:          any key of STYLES, set to True
    """
    codes = [STYLES[k] for k, v in style.items() if k in STYLES and v]
    for param, offset in [('color', 30), ('background', 40)]:
        color = style.get(param)
        if color is None or color == "":
            continue
        if isinstance(color, (list, tuple)):
            codes.extend([offset + 8, 2, *color])
        elif isinstance(color, int):
            codes.extend([offset + 8, 5, color])
        elif color in COLORS:
            codes.append(offset + 60 * bool(style.get('bright')) + COLORS.index(color))
        else:
            raise ValueError(f"Bad color '{color}'")
    return f"\x1b[{';'.join(map(str, codes))}m{text}\x1b[0m" if codes else text


def _supports_colors(stream):
    """ Check whether the given stream is a terminal that supports colors (see https://no-color.org for NO_COLOR). """
    try:
        if 'NO_COLOR' in os.environ or not stream.isatty():
            return False
    except Exception:
        return False
    if sys.platform == "win32" and 'ANSICON' not in os.environ:
        import ctypes
        k = ctypes.windll.kernel32
        k.GetStdHandle.restype, k.SetConsoleMode.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_uint32]
        # 7 = processed output | wrap at end of line | virtual terminal processing (that is, ANSI sequences)
        return any([k.SetConsoleMode(k.GetStdHandle(n), 7) for n in (-11, -12)])
    return True


class BasicFormatter(logging.Formatter):
    """ Log formatter supporting %f (milliseconds) in the date format. """
    def formatTime(self, record, datefmt=None):
        return super().formatTime(record, (datefmt or DEFAULT_DATE_FORMAT).replace("%f", f"{int(record.msecs):03d}"))


class ColoredFormatter(BasicFormatter):
    """ Log formatter coloring the fields and the message according to the level.
    
    :param fmt:          log format
    :param datefmt:      date format
    :param level_styles: styles per level name (default: DEFAULT_LEVEL_STYLES)
    :param field_styles: styles per field name (default: DEFAULT_FIELD_STYLES)
    """
    def __init__(self, fmt=None, datefmt=None, level_styles=None, field_styles=None):
        self.level_styles = _normalize(DEFAULT_LEVEL_STYLES if level_styles is None else level_styles)
        self.field_styles = _normalize(DEFAULT_FIELD_STYLES if field_styles is None else field_styles)
        super().__init__(self._colorize(fmt or DEFAULT_LOG_FORMAT), datefmt)
    
    def _colorize(self, fmt):
        """ Color the fields of a log format ; the text stuck to a single colored field gets the same color. """
        # hide the fields so that a whitespace inside a field (e.g. "%(levelno) d") is not considered as a separator
        fields = []
        def _hide(m):
            fields.append((m.group(), self.field_styles.get(m.group(1).lower())))
            return f"\0{len(fields)-1}\0"
        show = lambda s, styled: re.sub(r"\0(\d+)\0", lambda m: _style(fields[int(m.group(1))][0],
                                                          **(styled and fields[int(m.group(1))][1] or {})), s)
        result = ""
        for part in re.split(r"(\s+)", FIELD.sub(_hide, fmt)):
            styles = [s for s in (fields[int(i)][1] for i in re.findall(r"\0(\d+)\0", part)) if s]
            result += _style(show(part, False), **styles[0]) if len(styles) == 1 else show(part, True)
        return result
    
    def format(self, record):
        name = record.levelname.lower()
        style = self.level_styles.get(ALIASES.get(name, name))
        if style:
            # work on a copy, as the record is shared with the other handlers
            record = logging.makeLogRecord(record.__dict__)
            record.msg = _style(str(record.msg), **style)
        return super().format(record)


class _ExtraFields(logging.Filter):
    """ Filter adding the fields 'hostname', 'programname' and 'username' to log records. """
    FIELDS = {"hostname", "programname", "username"}
    
    def __init__(self):
        super().__init__()
        from getpass import getuser
        from socket import gethostname
        self.hostname, self.username = gethostname(), getuser()
        self.programname = os.path.basename(sys.argv[0] if sys.argv and sys.argv[0] not in ["", "-c"] else \
                                            sys.executable or "python")
    
    def filter(self, record):
        for field in self.FIELDS:
            setattr(record, field, getattr(self, field))
        return True


class StandardErrorHandler(logging.StreamHandler):
    """ Stream handler following sys.stderr when it is replaced. """
    def __init__(self):
        logging.Handler.__init__(self)
    
    @property
    def stream(self):
        return sys.stderr


def _install_syslog(logger, level):
    """ Log to the system log ; this does nothing if this is not available. """
    if sys.platform in ["darwin", "win32"]:
        return
    for h in logger.handlers[:]:
        if isinstance(h, logging.handlers.SysLogHandler):
            logger.removeHandler(h)
            h.close()
    address = "/dev/log" if os.path.exists("/dev/log") else ("localhost", logging.handlers.SYSLOG_UDP_PORT)
    try:
        h = logging.handlers.SysLogHandler(address, logging.handlers.SysLogHandler.LOG_USER)
    except OSError:
        return
    h.setLevel(level)
    h.addFilter(_ExtraFields())
    h.setFormatter(logging.Formatter(DEFAULT_SYSLOG_FORMAT))
    logger.addHandler(h)


def install(level=None, logger=None, fmt=None, datefmt=None, stream=None, milliseconds=False, syslog=False,
            isatty=None, reconfigure=True, level_styles=None, field_styles=None):
    """ Install a (colored, if supported) stream handler, replacing the existing one for the same stream.
    
    :param level:        log level (name or integer)
    :param logger:       logger to be configured (default: root logger)
    :param fmt:          log format
    :param datefmt:      date format
    :param stream:       output stream (default: sys.stderr)
    :param milliseconds: display milliseconds
    :param syslog:       also log to the system log, with the given level or with the same one if True
    :param isatty:       force (True) or disable (False) colors
    :param reconfigure:  whether an existing handler is replaced or left as is
    :param level_styles: see ColoredFormatter
    :param field_styles: see ColoredFormatter
    """
    level = DEFAULT_LOG_LEVEL if level is None else level
    level = getattr(logging, level.upper(), DEFAULT_LOG_LEVEL) if isinstance(level, str) else level
    logger, stream = logger or logging.getLogger(), stream or sys.stderr
    streams = [sys.stdout, sys.stderr] if stream in [sys.stdout, sys.stderr] else [stream]
    # look for an existing handler for the same stream, including in the parents as messages would be duplicated
    filters, l = [], logger
    while l:
        old = next((h for h in l.handlers if isinstance(h, logging.StreamHandler) and h.stream in streams), None)
        if old:
            if not reconfigure:
                return
            l.removeHandler(old)
            logger, filters = l, [f for f in old.filters if not isinstance(f, _ExtraFields)]
            break
        l = l.parent if l.propagate else None
    if syslog:
        _install_syslog(logger, level if syslog is True else syslog)
    fmt, datefmt = fmt or DEFAULT_LOG_FORMAT, datefmt or DEFAULT_DATE_FORMAT
    if milliseconds and "%(msecs)" not in fmt and "%f" not in datefmt:
        fmt = re.sub(r"%\(asctime\)[#0 +-]*\d*s", r"\g<0>,%(msecs)03d", fmt)
    handler = StandardErrorHandler() if stream is sys.stderr else logging.StreamHandler(stream)
    handler.setLevel(level)
    for f in filters:
        handler.addFilter(f)
    if _ExtraFields.FIELDS.intersection(FIELD.findall(fmt)):
        handler.addFilter(_ExtraFields())
    if _supports_colors(stream) if isatty is None else isatty:
        handler.setFormatter(ColoredFormatter(fmt, datefmt, level_styles=level_styles, field_styles=field_styles))
    else:
        handler.setFormatter(BasicFormatter(fmt, datefmt))
    if logger.getEffectiveLevel() > level:
        logger.setLevel(level)
    logger.addHandler(handler)
