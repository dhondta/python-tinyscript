"""Input functions' tests.

"""
from io import StringIO

from tinyscript.features.loglib import logger as ts_logger
from tinyscript.helpers.common import b
from tinyscript.helpers.constants import TTY
from tinyscript.helpers.inputs import *

from utils import *


class TestHelpersInputs(TestCase):
    def test_input_functions(self):
        clear()
        temp_stdout(self)
        temp_stdin(self, "test\n")
        self.assertEqual(std_input(), "test")
        temp_stdin(self, "test\n")
        self.assertEqual(std_input("test", ["red", "green"]), "test")
        temp_stdin(self, "y\n")
        self.assertTrue(confirm())
        temp_stdin(self, "test\n")
        self.assertEqual(user_input(), "test")
        temp_stdin(self, "1\n")
        self.assertTrue(user_input(choices=["1", "2"]))
        temp_stdin(self, "1\n")
        self.assertTrue(user_input(choices=["1", "2"], style="red_on_green"))
        temp_stdin(self, "Yes\n")
        self.assertTrue(user_input(choices=["Yes", "No"]))
        temp_stdin(self, "yes\n")
        self.assertTrue(user_input(choices=["Yes", "No"]))
        temp_stdin(self, "Yes\n")
        self.assertTrue(user_input(choices=["yes", "no"]))
        temp_stdin(self, "y\n")
        self.assertTrue(user_input(choices=["(Y)es", "(N)o"]))
        temp_stdin(self, "\n")
        self.assertEqual(user_input(default="test"), "test")
        temp_stdin(self, "test\n")
        self.assertEqual(user_input(choices=lambda v: v in ["test"]), "test")
        temp_stdin(self, "\n")
        self.assertIs(user_input(), None)
        temp_stdin(self, "bad\n1\n")
        self.assertIsNotNone(user_input(choices=["1", "2"], required=True))
    
    def test_capture_functions(self):
        with Capture() as (out, err):
            print("987654321")
            ts_logger.info("123456789")
        self.assertEqual("987654321", out.text)
        self.assertIn("123456789", err.text)
        def dummy(): print("TEST")
        silent_dummy = silent(dummy)
        with Capture(err=False) as out:
            silent_dummy()
        self.assertEqual(str(repr(out)), "")
        captured_dummy = capture(dummy)
        r, out, err = captured_dummy()
        self.assertEqual(out, "TEST")
    
    def test_keystrokes_function(self):
        # use a fake pynput, as the real one needs a graphical session and would send the keys to the focused window
        from types import ModuleType, SimpleNamespace
        keyboard, calls, out = ModuleType("pynput.keyboard"), [], StringIO()
        keyboard.Key, keyboard.Listener = SimpleNamespace(), None
        char = lambda c: SimpleNamespace(char=c)
        def _press(key, actions, silent=True):
            hotkeys(actions, silent)
            keyboard.Listener.call_args[1]['on_press'](key)
        with mock_patch.dict("sys.modules", {'pynput': ModuleType("pynput"), 'pynput.keyboard': keyboard}), \
             mock_patch("tinyscript.helpers.inputs._keyboard", SimpleNamespace(press=None)), \
             mock_patch("tinyscript.helpers.inputs.stdin_flush"), mock_patch.object(keyboard, "Listener") as listener:
            with mock_patch("sys.stdout", out):
                _press(char("t"), {'t': "TEST1"})
                _press(char("t"), {'t': ("TEST2", sys.stdout)})
            self.assertEqual(out.getvalue(), "TEST1\nTEST2")
            _press(char("t"), {'t': lambda: ("TEST3", calls.append)})
            _press(char("a"), {'t': ("TEST", calls.append)})
            self.assertEqual(calls, ["TEST3"])
            self.assertRaises(ValueError, _press, char("a"), {'t': "TEST"}, False)
            self.assertRaises(TypeError, _press, char("t"), {'t': ("TEST", "BAD_OUTPUT_HANDLER")})
            self.assertTrue(listener.return_value.stop.called)
        # the keyboard controller must be loaded when pynput is usable
        from tinyscript.helpers import inputs
        keyboard.Controller = lambda: "controller"
        with mock_patch.dict("sys.modules", {'pynput': ModuleType("pynput"), 'pynput.keyboard': keyboard}):
            self.assertEqual(vars(inputs)['__load_kb'](), "controller")
        # without a graphical session, this does nothing
        with mock_patch("tinyscript.helpers.inputs._keyboard", None):
            self.assertIsNone(hotkeys({'t': "TEST"}))
    
    def test_styling_functions(self):
        STR = "test string"
        self.assertIsNotNone(colored(STR, "green"))
        self.assertRaises(ValueError, colored, STR, "BAD_COLOR")
        self.assertRaises(ValueError, colored, STR, "bold")
        self.assertIsNotNone(colored(STR, "black", "green"))
        self.assertRaises(ValueError, colored, STR, "black", "BAD_COLOR")
        self.assertRaises(ValueError, colored, STR, "black", "bold")
        self.assertIsNotNone(colored(STR, "black", "green", "bold"))
        self.assertRaises(ValueError, colored, STR, "black", "green", "BAD_MODIFIER")
        self.assertRaises(ValueError, colored, STR, "black", "green", "red")
        self.assertRaises(ValueError, colored, STR, "black", "green", ["bold", "BAD_MODIFIER"])
        self.assertIsNotNone(colored(STR, style="bold_on_green"))
        self.assertIsNotNone(colored(STR, style=["bold", "underlined", "green"]))
        self.assertIsNotNone(colored(STR, palette="solarized"))
        # style argument has precedence on color, on_color and attrs
        a = getattr(self, "assert%sEqual" % ["", "Not"][TTY])
        a(colored(STR, "black", "green", "bold"), colored(STR, "black", "green", "bold", "bold_yellow_on_red"))
        self.assertIsNotNone(colored(STR, "bold", style="bold_yellow_on_red"))
        if TTY:
            self.assertRaises(AttributeError, colored, STR, style="BAD_STYLE")

