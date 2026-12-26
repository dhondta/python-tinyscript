"""Logging module assets' tests.

"""
import logging.handlers
from io import StringIO

from tinyscript.features.loglib import *

from utils import *


class TestLogging(TestCase):
    def setUp(self):
        args.verbose = True
        configure_logger(globals(), False)
    
    def tearDown(self):
        args.verbose = False
        configure_logger(globals(), False)

    def test_base_logger(self):
        temp_stdout(self)
        self.assertIsNot(logger, None)
        self.assertIs(logger.info("test"), None)
        self.assertIs(logger.warning("test"), None)
        self.assertIs(logger.error("test"), None)
        self.assertIs(logger.critical("test"), None)
        self.assertIs(logger.debug("test"), None)
    
    def test_enhanced_logger(self):
        temp_stdout(self)
        configure_logger(globals(), False, True)
        self.assertIs(logger.success("test"), None)
        self.assertIs(logger.failure("test"), None)
        self.assertIs(logger.time("test"), None)
        self.assertIs(logger.step("test"), None)
        self.assertIs(logger.interact("test"), None)
        self.assertIsNot(logging.RelativeTimeColoredFormatter().format(FakeLogRecord()), None)
    
    def test_colored_output(self):
        out, l = StringIO(), logging.getLogger("test-colors")
        l.propagate = False
        kw = {'logger': l, 'stream': out, 'fmt': "[%(levelname)s] %(name)s-%(username)s %(message)s"}
        for _ in range(2):  # the existing handler must be replaced
            cologs.install("DEBUG", isatty=True, **kw)
        l.warning("hello %s", "world")
        user = l.handlers[0].filters[0].username
        self.assertEqual(out.getvalue(), f"\x1b[1;30m[WARNING]\x1b[0m \x1b[34mtest-colors\x1b[0m-\x1b[33m{user}\x1b[0m "
                                         "\x1b[33mhello world\x1b[0m\n")
        out.truncate(0), out.seek(0)
        cologs.install("DEBUG", **kw)  # not a terminal, hence no color
        l.info("hello")
        self.assertEqual(out.getvalue(), f"[INFO] test-colors-{user} hello\n")
        self.assertRaises(ValueError, cologs._style, "test", color="bad")
        self.assertEqual(cologs._style("test", color=(1, 2, 3), background=4),
                         "\x1b[38;2;1;2;3;48;5;4mtest\x1b[0m")
    
    def test_logfile_and_syslog(self):
        temp_stdout(self)
        l, path = logging.getLogger("test-outputs"), "test-logfile.log"
        l.propagate = False
        records = []
        class SysLog(logging.handlers.SysLogHandler):
            def __init__(self, *args, **kwargs):
                logging.Handler.__init__(self)
            def emit(self, record):
                records.append(self.format(record))
            def close(self):
                logging.Handler.close(self)
        try:
            with mock_patch("logging.handlers.SysLogHandler", SysLog), mock_patch("sys.platform", "linux"):
                SysLog.LOG_USER = 1
                for _ in range(2):  # handlers must not be duplicated
                    logging.configLogger(l, "INFO", fmt="%(levelname)s %(message)s", logfile=path, syslog=True)
                l.warning("test message")
            with open(path) as f:
                self.assertEqual(f.read(), "WARNING test message\n")
            self.assertEqual(len(records), 1)
            self.assertTrue(records[0].endswith("WARNING test message"))
        finally:
            for h in l.handlers[:]:
                l.removeHandler(h)
                h.close()
            remove(path)
    
    def test_multi_level_debug(self):
        temp_stdout(self)
        args.verbose = 3
        configure_logger(globals(), True)
        self.assertIs(logger.debug("test"), None)
        delattr(args, "verbose")
        configure_logger(globals(), True)
        self.assertIs(logger.critical("test"), None)

