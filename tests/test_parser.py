"""Parser module assets' tests.

"""
from tinyscript import *
from tinyscript.parser import *
import atexit
from tinyscript.parser import _make_report, _save_config, ProxyArgumentParser
from tinyscript.report.report import check_pdf_support

from utils import *


for k, v in FIXTURES.items():
    globals()[k] = v

# the libraries of WeasyPrint are not commonly installed on Windows ; HTML is then the default
FORMATS = ["md", "html" if WINDOWS and check_pdf_support() else "pdf"]
INI = tmpf(ext="ini")
INI_CONF = """[main]
arg1 = test
arg2 = True"""


def _no_pango(name, *args, __import=__import__, **kwargs):
    if name == "weasyprint":
        raise OSError("cannot load library 'libpango-1.0-0'")
    return __import(name, *args, **kwargs)


class TestParser(TestCase):
    @classmethod
    def setUpClass(cls):
        # collect ProxyArgumentParser object reference from the scope of tinyscript to reuse it afterwards (as it will
        #  be overwritten with the reference of a real parser each time initialize(...) is called)
        global proxy_parser
        proxy_parser = parser
        cls.argv = sys.argv[1:]  # backup input arguments
    
    @classmethod
    def tearDownClass(cls):
        sys.argv[1:] = cls.argv  # restore input arguments
        # do not run the exit handler of the last initialization (e.g. generating a report) when the tests end
        atexit.unregister(sys.modules['tinyscript.parser'].AT_EXIT)
    
    def setUp(self):
        global parser
        if '__docformat__' in globals():
            del globals()['__docformat__']
        parser = proxy_parser  # reuse the original proxy parser reference
    
    def test_input_arguments(self):
        sys.argv[1:] = ["--arg1", "test", "-b"]
        parser.add_argument("-a", "--arg1")
        parser.add_argument("-b", "--boolean", action="store_true")
        initialize()
        self.assertEqual(args.boolean, True)
        self.assertRaises(AttributeError, getattr, args, "does_not_exist")
        self.assertEqual(args.arg1, "test")
    
    def test_subparser(self):
        temp_stdout(self)
        sys.argv[1:] = ["subtest", "-b", "test"]
        test = parser.add_subparsers().add_parser("subtest", parents=[parser])
        test.add_argument("-b", "--arg2")
        initialize()
    
    def test_argument_conflicts(self):
        sys.argv[1:] = []
        parser.add_argument("-v", dest="v_opt_overwritten")
        initialize()
        self.assertEqual(args.v_opt_overwritten, None)
        # default verbose option still exists as only "-v" was overwritten
        self.assertEqual(args.verbose, False)
    
    def test_extended_help_with_required_arguments(self):
        global parser
        for argv in [["-hh"], ["value", "-hhh"], ["-h", "-h"], ["--help", "--help"], ["-h", "--help"]]:
            parser = proxy_parser
            temp_stdout(self)
            sys.argv[1:] = argv
            parser.add_argument("required")
            with self.assertRaises(SystemExit) as cm:
                initialize()
            self.assertEqual(cm.exception.code, 0, argv)
            self.assertIn(FIXTURES['__details__'], sys.stdout.getvalue(), argv)
            self.assertIn("-h, --help", sys.stdout.getvalue(), argv)
    
    def test_help_message_variants(self):
        # multi-level help
        globals()['__details__'] = ["first level", "second level", "unused"]
        for i in range(1, 5):
            sys.argv[1:] = ["-{}".format(i * "h")]
            self.assertRaises(SystemExit, initialize)
        globals()['__details__'] = "single extra level"
        for i in range(1, 5):
            sys.argv[1:] = ["-{}".format(i * "h")]
            self.assertRaises(SystemExit, initialize)
        del globals()['__details__']
        # help's documentation formats
        globals()['__docformat__'] = "BAD"
        self.assertRaises(ValueError, initialize)
        for fmt in ["html", "md", "rst", "textile", None]:
            globals()['__docformat__'] = fmt
            parser.add_argument("--opt1")
            parser.add_argument("--opt2", action="store_true")
            sys.argv[1:] = ["--help"]
            self.assertRaises(SystemExit, initialize)
    
    def test_initialization_flags(self):
        sys.argv[1:] = ["--stats"]
        initialize(
            add_banner=False,
            add_config=False,
            add_demo=True,
            add_interact=True,
            add_progress=True,
            add_step=True,
            add_time=True,
            add_version=True,
            add_wizard=True,
            multi_level_debug=True,
            short_long_help=False,
            ext_logging=True,
        )
        self.assertFalse(args.interact)
        self.assertFalse(args.progress)
        self.assertFalse(args.relative)
        self.assertTrue(args.stats)
        self.assertFalse(args.step)
        self.assertFalse(args.syslog if LINUX else hasattr(args, "syslog"))  # only added on Linux
        self.assertFalse(args.timings)
        self.assertEqual(args.verbose, 0)
        self.assertIs(args.logfile, None)
        self.assertRaises(TypeError, initialize, bad_arg=True)
    
    def test_write_config(self):
        sys.argv[1:] = ["--arg1", "test", "--arg2", "-w", INI]
        parser.add_argument("-a", "--arg1")
        parser.add_argument("-b", "--arg2", action="store_true")
        initialize(add_config=True)
        _save_config(globals())
        with open(INI) as f:
            ini = f.read().strip()
        self.assertIn("arg1", ini)
        self.assertIn("arg2", ini)
        remove(INI)
    
    def test_read_config(self):
        temp_stdout(self)
        with open(INI, 'w') as f:
            f.write(INI_CONF)
        sys.argv[1:] = ["-r", INI]
        parser.add_argument("-a", "--arg1")
        parser.add_argument("-b", "--arg2", action="store_true")
        initialize(add_config=True)
        self.assertEqual(args.arg1, "test")
        self.assertTrue(args.arg2)
        remove(INI)
    
    def test_noargs_empty_config(self):
        temp_stdout(self)
        sys.argv[1:] = []
        # SystemExit is raised as the default "config.ini" does not exist
        self.assertRaises(SystemExit, initialize, noargs_action="config")
    
    def test_noargs_help(self):
        temp_stdout(self)
        sys.argv[1:] = []
        # SystemExit is raised with code 0 as the help message is displayed then it exits
        self.assertRaises(SystemExit, initialize, noargs_action="help")
    
    def test_noargs_interact(self):
        sys.argv[1:] = []
        initialize(noargs_action="interact")
        self.assertTrue(args.interact)
        self.assertEqual(str(args.host), "127.0.0.1")
        self.assertEqual(args.port, 12345)
    
    def test_noargs_notify(self):
        sys.argv[1:] = []
        initialize(noargs_action="notify")
        self.assertTrue(args.notify)
        # do not display the errors logged by the next tests as desktop notifications
        handlers = [h for h in logger.handlers if type(h).__name__ == "NotificationHandler"]
        self.assertEqual(len(handlers), 1)
        logger.removeHandler(handlers[0])
    
    def test_noargs_progress(self):
        sys.argv[1:] = []
        initialize(noargs_action="progress")
        self.assertTrue(args.progress)
    
    def test_noargs_step(self):
        sys.argv[1:] = []
        initialize(noargs_action="step")
        self.assertTrue(args.step)
    
    def test_noargs_time(self):
        sys.argv[1:] = []
        initialize(noargs_action="time")
        self.assertTrue(args.stats)
        self.assertFalse(args.timings)
    
    def test_noargs_usage(self):
        sys.argv[1:] = []
        # SystemExit is raised with code 0 as the usage is displayed then it exits
        with self.assertRaises(SystemExit):
            initialize(noargs_action="usage")
    
    def test_noargs_version(self):
        temp_stdout(self)
        sys.argv[1:] = []
        # SystemExit is raised with code 0 as the version is displayed then it exits
        with self.assertRaises(SystemExit):
            initialize(noargs_action="version")
    
    def test_noargs_wizard(self):
        temp_stdout(self)
        temp_stdin(self, "\n")
        sys.argv[1:] = []
        initialize(noargs_action="wizard")
    
    def test_noargs_action(self):
        sys.argv[1:] = []
        initialize(noargs_action="demo")
        # __examples__ = ["-v"]
        self.assertTrue(args.verbose)
    
    def test_bad_noargs_action(self):
        sys.argv[1:] = []
        with self.assertRaises(ValueError):
            initialize(noargs_action="does_not_exist")
    
    def test_scriptname_banner(self):
        sys.argv[1:] = []
        initialize(add_banner=True)
        gd = globals()
        gd['BANNER_FONT'] = "standard"
        initialize()
    
    def test_report_good_function(self):
        temp_stdout(self)
        sys.argv[1:] = []
        initialize(report_func=lambda: (Title("Test"), ))
        self.assertEqual(args.output, FORMATS[-1])
        self.assertIs(args.title, None)
        self.assertIs(args.css, None)
        self.assertEqual(args.theme, "default")
        self.assertIs(args.filename, None)
    
    def test_report_without_weasyprint(self):
        global parser
        temp_stdout(self)
        if "pdf" in FORMATS:
            self.assertIsNone(check_pdf_support())
        with mock_patch.dict("sys.modules", {'weasyprint': None}):
            self.assertIn("WeasyPrint", check_pdf_support())
            # default format: use HTML instead
            sys.argv[1:] = []
            initialize(report_func=lambda: (Title("Test"), ))
            self.assertEqual(args.output, "html")
            # explicitly requested: fail at startup
            parser = proxy_parser  # initialize(...) replaces the proxy parser with the real one
            sys.argv[1:] = ["--output", "pdf"]
            with mock_patch("sys.stderr"):
                self.assertRaises(SystemExit, initialize, report_func=lambda: (Title("Test"), ))
            # another format: no check
            parser = proxy_parser
            sys.argv[1:] = ["--output", "md"]
            initialize(report_func=lambda: (Title("Test"), ))
            self.assertEqual(args.output, "md")
        # WeasyPrint installed without its system libraries
        modules = {k: v for k, v in sys.modules.items() if k.split(".")[0] != "weasyprint"}
        with mock_patch.dict("sys.modules", modules, clear=True), mock_patch("builtins.__import__", _no_pango):
            self.assertIn("Pango", check_pdf_support())
        sys.argv[1:] = []
    
    def test_report_bad_function(self):
        temp_stdout(self)
        sys.argv[1:] = []
        initialize(report_func="bad report function")
        self.assertFalse(hasattr(args, "output"))
        self.assertFalse(hasattr(args, "title"))
        self.assertFalse(hasattr(args, "css"))
        self.assertFalse(hasattr(args, "theme"))
        self.assertFalse(hasattr(args, "filename"))

    
    def test_command_keyword_argument(self):
        sys.argv[1:] = []
        parser.add_argument("--opt")
        initialize(command=["test-tool", "--opt", "test"])
        self.assertEqual(args.opt, "test")
    
    def test_renamed_options_with_subcommand(self):
        sys.argv[1:] = ["subtest"]
        parser.add_argument("-r", "--relative", help="clashes with the option of ext_logging")
        parser.add_subparsers(dest="command").add_parser("subtest", help="subcommand")
        initialize(ext_logging=True)
        self.assertEqual(args.command, "subtest")
        self.assertEqual(args._collisions.get("relative"), "relative_time")
        self.assertFalse(args.relative_time)
    
    def test_read_config_missing_store_const(self):
        temp_stdout(self)
        with open(INI, 'w') as f:
            f.write("[main]\n")
        sys.argv[1:] = ["-r", INI]
        parser.add_argument("-c", "--const", action="store_const", const=1)
        initialize(add_config=True)
        self.assertIsNone(args.const)
        remove(INI)
    
    def test_write_config_without_private_attributes(self):
        sys.argv[1:] = ["--arg1", "test", "-w", INI]
        parser.add_argument("-a", "--arg1")
        initialize(add_config=True)
        _save_config(globals())
        with open(INI) as f:
            ini = f.read()
        self.assertIn("arg1 = test", ini)
        self.assertNotIn("_command", ini)
        remove(INI)
    
    def test_requirements_do_not_affect_setuptools(self):
        # forcing the standard distutils breaks setuptools from Python 3.12
        with mock_patch.dict("os.environ"):
            os.environ.pop("SETUPTOOLS_USE_DISTUTILS", None)
            sys.argv[1:] = []
            initialize()
            self.assertNotIn("SETUPTOOLS_USE_DISTUTILS", os.environ)
    
    def test_single_exit_handler(self):
        sys.argv[1:] = []
        handlers = []
        unregister = lambda f: handlers.remove(f) if f in handlers else None
        with mock_patch("atexit.register", handlers.append), mock_patch("atexit.unregister", unregister):
            for _ in range(2):
                globals()['parser'] = proxy_parser  # initialize(...) replaces the proxy parser with the real one
                initialize()
        self.assertEqual(len(handlers), 1)
    
    def test_report_generation(self):
        global parser
        temp_stdout(self)
        report = tmpf("report", "")[:-1]
        for fmt in FORMATS:
            parser = proxy_parser  # initialize(...) replaces the proxy parser with the real one
            sys.argv[1:] = ["--output", fmt, "--filename", report, "--title", "Test"]
            initialize(report_func=lambda: (Title("Test"), Text("test")))
            _make_report(globals(), lambda: (Title("Test"), Text("test")))
            self.assertTrue(exists(f"{report}.{fmt}"))
            remove(f"{report}.{fmt}")
    
    def test_config_with_subcommands(self):
        global parser
        temp_stdout(self)
        def _parser():
            parser.add_argument("--x", default="a")
            sp = parser.add_subparsers(dest="cmd")
            run = sp.add_parser("run", help="run")
            run.add_argument("--foo")
            fast = run.add_subparsers(dest="mode").add_parser("fast", help="fast")
            fast.add_argument("-n", type=int, default=1)
            sp.add_parser("other", help="other").add_argument("--bar")
        expected = {'x': "b", 'cmd': "run", 'foo': "bar", 'mode': "fast", 'n': 3}
        # write the config: each option goes to the section of its parser
        sys.argv[1:] = ["--x", "b", "-w", INI, "run", "--foo", "bar", "fast", "-n", "3"]
        _parser()
        initialize(add_config=True)
        self.assertEqual({k: getattr(args, k) for k in expected}, expected)
        _save_config(globals())
        from configparser import ConfigParser
        ini = ConfigParser()
        ini.read(INI)
        self.assertEqual({s: dict(ini[s]) for s in ini.sections()},
                         {'main': {'x': "b", 'cmd': "run"}, 'run': {'foo': "bar", 'mode': "fast"}, 'fast': {'n': "3"}})
        # read it back, without being asked for any input
        parser = proxy_parser
        sys.argv[1:] = ["-r", INI]
        _parser()
        with mock_patch("tinyscript.argreparse.user_input", side_effect=AssertionError("input asked")):
            initialize(add_config=True)
        self.assertEqual({k: getattr(args, k) for k in expected}, expected)
        # an optional subcommand that is not in the config file is not asked for either
        with open(INI, 'w') as f:
            f.write("[main]\nx = z\n")
        parser = proxy_parser
        sys.argv[1:] = ["-r", INI]  # reading the config removed these tokens
        _parser()
        with mock_patch("tinyscript.argreparse.user_input", side_effect=AssertionError("input asked")):
            initialize(add_config=True)
        self.assertEqual((args.x, args.cmd), ("z", None))
        remove(INI)
    
    def test_config_with_lists(self):
        global parser
        temp_stdout(self)
        def _parser():
            parser.add_argument("pos", nargs="+")
            parser.add_argument("-e", "--exclude", nargs="*", default=[])
            parser.add_argument("-a", "--add", action="append")
            parser.add_argument("-n", "--none", nargs="*", default=[])
        expected = {'pos': ["p 1", "%Y-%m"], 'exclude': ["*.log", "a b/*"], 'add': ["x", "100%"], 'none': []}
        sys.argv[1:] = ["-w", INI, "p 1", "%Y-%m", "-e", "*.log", "a b/*", "-a", "x", "-a", "100%"]
        _parser()
        initialize(add_config=True)
        self.assertEqual({k: getattr(args, k) for k in expected}, expected)
        _save_config(globals())
        parser = proxy_parser
        sys.argv[1:] = ["-r", INI]
        _parser()
        with mock_patch("tinyscript.argreparse.user_input", side_effect=AssertionError("input asked")):
            initialize(add_config=True)
        self.assertEqual({k: getattr(args, k) for k in expected}, expected)
        remove(INI)
    
    def test_feature_options_after_subcommand(self):
        global parser
        temp_stdout(self)
        for argv, verbose, progress in [(["sub"], False, False), (["sub", "-v"], True, False),
                                        (["-v", "sub"], True, False), (["sub", "--progress", "-p", "x"], False, True),
                                        (["sub", "deep", "-v"], True, False)]:
            parser = proxy_parser
            sys.argv[1:] = argv
            sub = parser.add_subparsers(dest="command").add_parser("sub", help="subcommand")
            sub.add_argument("-p", "--path")  # clashes with the short option of --progress
            sub.add_subparsers(dest="subcommand").add_parser("deep", help="nested subcommand")
            initialize(add_progress=True)
            self.assertEqual((args.command, args.verbose, args.progress), ("sub", verbose, progress), argv)
            self.assertEqual(args.path, "x" if "-p" in argv else None)
