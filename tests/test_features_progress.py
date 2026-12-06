"""Progress management module assets' tests.

"""
from tinyscript.features.progress import set_progress_items

from utils import *


args.progress = True
set_progress_items(globals())


class TestProgress(TestCase):    
    def test_progress_setup(self):
        g = globals().keys()
        self.assertTrue(args.progress)
        self.assertIn("progress_manager", g)

    def test_progress_manager(self):
        p = progress_manager
        temp_stdout(self)
        p.start(total=10)
        self.assertIsNotNone(p._tqdm)
        p.update(5)
        p.update(10)
        p.stop()
        self.assertIsNone(p._tqdm)

    def test_progress_bar(self):
        for i in progressbar(10):
            continue
        for i in progressbar([1, 2, 3]):
            continue
    
    def test_progress_disabled(self):
        a = FakeNamespace()
        a.progress = False
        g = {'args': a}
        set_progress_items(g)
        self.assertEqual(list(g['progressbar'](3)), [0, 1, 2])
        self.assertEqual(list(g['progressbar']([1, 2], desc="test")), [1, 2])
        p = g['progress_manager']
        self.assertEqual(list(p.range(2)), [0, 1])
        self.assertIsNone(p.update(1))
        p.stop()
