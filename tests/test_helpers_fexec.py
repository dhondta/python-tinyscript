"""Execution functions' tests.

"""
from time import monotonic
from tinyscript import logging, shutil
from tinyscript.helpers.constants import WINDOWS
from tinyscript.helpers.fexec import *
from tinyscript.helpers.path import Path, TempPath

from utils import mock_patch, sys, TestCase


logger = logging.getLogger("test-exec-log")


TEST_SH = """#!/bin/bash
while true; do sleep .1; echo "."; >&2 echo "PATTERN$(echo $((1 + $RANDOM % 3)))"; done"""


@process
def f1():
    pass


@process
def f3(path, content=""):
    with open(path, 'w') as f:
        f.write(content)


@thread
def f2():
    pass


class TestHelpersFexec(TestCase):
    @classmethod
    def setUpClass(cls):
        global SH, TPATH
        TPATH = TempPath(prefix="tinyscript-test_", length=8)
        if not WINDOWS:
            SH = TPATH.joinpath("test.sh")
            SH.write_text(TEST_SH)
    
    @classmethod
    def tearDownClass(cls):
        TPATH.remove()
    
    def test_execution_functions(self):
        if not WINDOWS:
            self.assertIsNotNone(execute("id"))
            self.assertIsNotNone(execute("sleep 10", timeout=1))
            self.assertIsNotNone(execute("sleep 10", shell=True, timeout=1))
            # macOS raises this error when the process of the group has already exited
            with mock_patch("os.killpg", side_effect=PermissionError):
                self.assertIsNotNone(execute("sleep 10", shell=True, timeout=1))
            self.assertRaises(Exception, execute, "sleep 10", timeout=1, reraise=True)
            self.assertIsNotNone(execute(Path(shutil.which("id"))))
            self.assertIsNotNone(execute_and_log("id"))
            self.assertIsNotNone(execute_and_log(["id"], shell=True))
            self.assertIsNotNone(execute_and_log("id 123456789", logger=logging.getLogger("test-exec-log-2")))
            out, err, retc = execute_and_kill("id", patterns=["TEST"])
            self.assertIsNotNone(out)
            self.assertEqual(retc, 0)
            out, err, retc = execute_and_kill(["/bin/bash", str(SH)], patterns=["PATTERN1"])
            self.assertIn(b"PATTERN1", err)
            self.assertNotEqual(retc, 0)
            self.assertIsNotNone(filter_bin("cat", "id", "netstat", "whoami"))
        self.assertIsNotNone(f1())
        self.assertIsNotNone(f2())
        self.assertIsNone(processes_clean())
        self.assertIsNone(threads_clean())
        self.assertEqual(apply([lambda x: x+1, lambda x: x+2], (1, )), [2, 3])
    
    def test_execution_on_any_platform(self):
        python = f'"{sys.executable}" -c '
        for kw in [{}, {'shell': True}]:
            out, err, retc = execute(python + '"print(1234)"', returncode=True, **kw)
            self.assertEqual((out.strip(), retc), (b"1234", 0))
            start = monotonic()
            self.assertIsNotNone(execute(python + '"import time; time.sleep(30)"', timeout=1, **kw))
            self.assertLess(monotonic() - start, 20)
        out, _, retc = execute_and_kill([sys.executable, "-c", "print(1234)"])
        self.assertEqual((out.strip(), retc), (b"1234", 0))
    
    def test_process_with_spawn(self):
        # this is the default start method on macOS and Windows
        import multiprocessing
        method, path = multiprocessing.get_start_method(), str(TPATH.joinpath("spawned.txt"))
        multiprocessing.set_start_method("spawn", force=True)
        self.addCleanup(multiprocessing.set_start_method, method, force=True)
        p = f3(path, content="test")
        processes_clean()
        self.assertEqual(p.exitcode, 0)
        with open(path) as f:
            self.assertEqual(f.read(), "test")

