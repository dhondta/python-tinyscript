"""CLI layout objects' tests.

"""
import struct
from unittest import skipIf
from tinyscript.helpers.layout import *
from tinyscript.helpers.layout import _NoBorder
from tinyscript.helpers.termsize import get_terminal_size

from utils import mock_patch, TestCase, WINDOWS


class TestHelpersLayoutObjects(TestCase):
    def test_borderless_objects(self):
        nd = NameDescription("test", "test argument")
        self.assertNotIn("\n\n", str(nd))
        nd = NameDescription("test", "test argument", "test details")
        self.assertIn("\n\n", str(nd))
        data = [["h1", "h2"], ["v1", "v2"]]
        bt1 = BorderlessTable(data, header=False)
        self.assertIsNotNone(str(bt1))
        self.assertNotIn("-", str(bt1))
        bt2 = BorderlessTable(data)
        self.assertIsNotNone(str(bt2))
        self.assertIn("-", str(bt2))
        self.assertRaises(ValueError, BorderlessTable, "BAD_DATA")
        self.assertRaises(ValueError, BorderlessTable, [])
    
    def test_borderless_table_rendering(self):
        t = BorderlessTable([["h1", "h2"], ["red", "\u65e5\u672c"], ["x"]], title="T", indent=0)
        self.assertEqual(str(t), "\nT\n=\n\n h1   h2   \n --   --   \n red  \u65e5\u672c \n x         \n")
        # ANSI sequences are not counted in the width
        self.assertEqual(_NoBorder([["\x1b[31mred\x1b[0m", "a"], ["long", "b\nc"]]).table,
                         " \x1b[31mred\x1b[0m   a \n long  b \n       c ")
        with mock_patch("tinyscript.helpers.layout.get_terminal_size", return_value=(40, 24)):
            self.assertEqual(str(NameDescription("name", "one two three four")),
                             "\n    name              one two three \n" + " " * 22 + "four          \n")
        with mock_patch("tinyscript.helpers.layout.get_terminal_size", return_value=(5, 24)):
            self.assertEqual("".join(str(NameDescription("name", "test")).split()), "nametest")
    
    def test_borderless_table_narrow_terminal(self):
        for size in [(0, 0), (5, 40)]:
            with mock_patch("tinyscript.helpers.layout.get_terminal_size", return_value=size):
                t = BorderlessTable([["header 1", "header 2", "header 3"], ["a long value", "another one", "x"]])
                self.assertIn("x", str(t))
    
    def test_terminal_size_with_tput(self):
        # used on Windows when there is no console
        for outputs, size in [([b"100\n", b"30\n"], (100, 30)), ([b"0\n", b"0\n"], (80, 40)), (OSError, (80, 40))]:
            with mock_patch("platform.system", return_value="Windows"), \
                 mock_patch("tinyscript.helpers.termsize._get_terminal_size_windows", return_value=None), \
                 mock_patch("subprocess.check_output", side_effect=outputs):
                self.assertEqual(get_terminal_size(), size)
    
    @skipIf(WINDOWS, "fcntl is not available on Windows")
    def test_terminal_size_unknown(self):
        # a new pseudo-terminal reports a size of 0x0, which must be taken as unknown
        with mock_patch("fcntl.ioctl", return_value=struct.pack("hh", 0, 0)), \
             mock_patch.dict("os.environ", {'COLUMNS': "100", 'LINES': "30"}):
            self.assertEqual(get_terminal_size(), (100, 30))
