"""CLI layout objects' tests.

"""
import struct
from tinyscript.helpers.layout import *
from tinyscript.helpers.termsize import get_terminal_size

from utils import mock_patch, TestCase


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
    
    def test_borderless_table_narrow_terminal(self):
        for size in [(0, 0), (5, 40)]:
            with mock_patch("tinyscript.helpers.layout.get_terminal_size", return_value=size):
                t = BorderlessTable([["header 1", "header 2", "header 3"], ["a long value", "another one", "x"]])
                self.assertIn("x", str(t))
    
    def test_terminal_size_unknown(self):
        # a new pseudo-terminal reports a size of 0x0, which must be taken as unknown
        with mock_patch("fcntl.ioctl", return_value=struct.pack("hh", 0, 0)), \
             mock_patch.dict("os.environ", {'COLUMNS': "100", 'LINES': "30"}):
            self.assertEqual(get_terminal_size(), (100, 30))
