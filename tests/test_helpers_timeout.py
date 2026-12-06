"""Timeout utility assets' tests.

"""
from tinyscript.helpers.timeout import timeout, Timeout

from unittest import skipIf

from utils import *


class TestHelpersTimeout(TestCase):
    def test_timeout_execution(self):
        if WINDOWS:
            self.assertRaises(NotImplementedError, timeout(1)(dummy_sleep))
        else:
            test = timeout(1)(dummy_sleep)
            self.assertIsNone(test())
            test = timeout(1, "", True)(dummy_sleep)
            self.assertRaises(TimeoutError, test)
            test = timeout(3)(dummy_sleep)
            self.assertEqual(test(), "TEST")
    
    @skipIf(WINDOWS, "SIGALRM does not exist on Windows")
    def test_timeout_details(self):
        # a float delay works (signal.alarm only handled whole seconds)
        with Timeout(0.2) as to:
            sleep(2)
            self.fail("not interrupted")
        # other exceptions are not suppressed
        with self.assertRaises(ValueError):
            with Timeout(1):
                raise ValueError("test")
        # the decorator keeps the function's metadata
        @timeout(1)
        def test_func():
            """ docstring """
        self.assertEqual((test_func.__name__, test_func.__doc__.strip()), ("test_func", "docstring"))
        # nested timeouts: the inner one does not cancel the outer one
        with self.assertRaises(TimeoutError):
            with Timeout(0.5, stop=True):
                with Timeout(0.1):
                    sleep(2)
                sleep(2)
                self.fail("outer timeout cancelled")
