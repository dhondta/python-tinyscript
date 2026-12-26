"""Keyboard listener tests.

"""
import os
from io import StringIO
from queue import Empty, Queue
from types import SimpleNamespace
from unittest import skipIf

from tinyscript.helpers.keys import KeyListener, _parse_keys

from utils import *


class TestHelpersKeys(TestCase):
    def test_keys_parsing(self):
        for text, keys in [("aé!", ["a", "é", "!"]),
                           ("\x05\n\t \x7f", ["ctrl+e", "enter", "tab", "space", "backspace"]),
                           ("\x1b", ["esc"]), ("\x1b[A\x1bOBq", ["up", "down", "q"]),
                           ("\x1b[6~\x1b[15~", ["page_down", "f5"]),
                           ("\x1b[1;5Cx", ["x"]), ("", [])]:
            self.assertEqual(list(_parse_keys(text)), keys)
    
    def test_no_terminal(self):
        for stream in [StringIO("test"), None]:
            with mock_patch("sys.stdin", None):
                listener = KeyListener(print, stream)
                self.assertFalse(listener.start())
                self.assertFalse(listener.running)
                listener.pause(), listener.resume(), listener.stop()
    
    @skipIf(WINDOWS, "pseudo-terminals are not available on Windows")
    def test_listener(self):
        import termios
        master, slave = os.openpty()
        keys, terminal = Queue(), os.fdopen(slave, "r")
        self.addCleanup(os.close, master)
        self.addCleanup(terminal.close)
        mode = lambda: termios.tcgetattr(slave)[3] & (termios.ICANON | termios.ECHO)
        original = mode()
        self.assertNotEqual(original, 0)
        with KeyListener(keys.put, terminal) as listener:
            self.assertTrue(listener.start())  # already started
            self.assertEqual(mode(), 0)
            os.write(master, "aé\x1b[A".encode())
            self.assertEqual([keys.get(timeout=5) for _ in range(3)], ["a", "é", "up"])
            # while paused, the terminal is in its original mode and can be read normally
            listener.pause()
            listener.pause()
            listener.resume()
            self.assertEqual(mode(), original)
            os.write(master, b"line\n")
            self.assertEqual(terminal.readline(), "line\n")
            self.assertRaises(Empty, keys.get, timeout=.2)
            listener.resume()
            self.assertEqual(mode(), 0)
            os.write(master, b"b")
            self.assertEqual(keys.get(timeout=5), "b")
        self.assertFalse(listener.running)
        self.assertEqual(mode(), original)
    
    @skipIf(WINDOWS, "pseudo-terminals are not available on Windows")
    def test_stop_from_callback(self):
        master, slave = os.openpty()
        keys, terminal = [], os.fdopen(slave, "r")
        self.addCleanup(os.close, master)
        self.addCleanup(terminal.close)
        listener = KeyListener(lambda k: (keys.append(k), listener.stop()), terminal)
        listener.start()
        thread = listener._thread
        os.write(master, b"ab")
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(keys, ["a"])
    
    def test_windows_keys(self):
        chars = list("a\xe0H\0;\x05")
        msvcrt = SimpleNamespace(kbhit=lambda: len(chars) > 0, getwch=lambda: chars.pop(0))
        with mock_patch("sys.platform", "win32"), mock_patch.dict("sys.modules", {'msvcrt': msvcrt}):
            self.assertEqual(KeyListener(print)._read(), ["a", "up", "f1", "ctrl+e"])
