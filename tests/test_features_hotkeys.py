"""Keystrokes module assets' tests.

"""
from tinyscript.features.hotkeys import set_hotkeys, BASE_HOTKEYS

from utils import *


class TestHotkeys(TestCase):
    def test_set_hotkeys(self):
        with mock_patch("tinyscript.features.hotkeys.hotkeys") as hotkeys:
            set_hotkeys({})
            hotkeys.assert_not_called()
            set_hotkeys({'HOTKEYS': "default"})
            hotkeys.assert_called_with(BASE_HOTKEYS)
            set_hotkeys({'HOTKEYS': {'l': "TEST"}})
            hotkeys.assert_called_with({'l': "TEST"})
            set_hotkeys({'HOTKEYS': ("default", {'l': "TEST"})})
            hotkeys.assert_called_with({**BASE_HOTKEYS, 'l': "TEST"})
            set_hotkeys({'HOTKEYS': ({'l': "TEST"}, "default")})
            hotkeys.assert_called_with(BASE_HOTKEYS)
        self.assertRaises(ValueError, set_hotkeys, {'HOTKEYS': "BAD"})

